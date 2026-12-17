#!/usr/bin/env python3
"""Optional TRL + PEFT driver for a binary chat classification diagnostic.

Use --inspect PROJECT before freezing a plan. training_run.py supplies --request and
--trace for actual jobs. No model, endpoint or filesystem root is compiled into this file.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import gc
from importlib.metadata import version
import json
import math
import os
from pathlib import Path
import random
import unicodedata

from contract_lib import load_structured
from training_plan import digest, positive, require, sha
from training_run import FROZEN, JOBS, schedule, write_once

SPLITS = ("train", "dev", "evaluation")
VERSIONS = ("torch", "transformers", "peft", "datasets", "accelerate", "trl")


def source_path(root, role):
    return root / "data" / (role + ".jsonl")


def read_rows(path):
    return [json.loads(s) for s in path.read_text(encoding="utf-8").splitlines() if s.strip()]


def validate_inputs(root):
    """Require the caller's group IDs and reject shared normalized inputs between splits."""
    seen, splits = {}, {}
    for role in SPLITS:
        ids = set()
        data = read_rows(source_path(root, role))
        for x in data:
            require(all(isinstance(x.get(k), str) and x[k].strip() for k in ("id", "source", "group", "text")),
                    "each record needs nonempty id, source, group and text")
            require(type(x["gold"]) is int and x["gold"] in (0, 1), "gold must be integer 0 or 1")
            require(x["id"] not in ids, f"duplicate id in {role}")
            ids.add(x["id"])
            if role == "evaluation":
                require(isinstance(x.get("dataset"), str) and x["dataset"].strip(), "label the evaluation dataset")
            norm = " ".join(unicodedata.normalize("NFKC", x["text"]).casefold().split())
            for k in (("group", x["group"]), ("content", digest(norm))):
                require(seen.setdefault(k, role) == role, "split contamination by group or normalized input")
        require(ids, "empty split")
        splits[role] = len(ids)
    return splits


def identity(root, model_dir):
    files = {p.name: sha(p) for p in sorted(model_dir.iterdir()) if p.is_file()
             and p.suffix in (".json", ".txt", ".model", ".safetensors", ".jinja")}
    require("config.json" in files and any(k.endswith(".safetensors") for k in files),
            "supply a local, complete safetensors checkpoint")
    driver = sha(Path(__file__))
    return dict(base_revision=digest(files), data_sha256=digest({s: sha(source_path(root, s)) for s in SPLITS}),
                evaluator_sha256=driver, driver_sha256=driver, versions={k: version(k) for k in VERSIONS})


def assign(rows, factors, seed):
    """Vary option order independently of gold. Shuffle targets inside source × order strata."""
    require(set(factors) == {"mapping", "pairing"} and factors["mapping"] in ("balanced", "direct")
            and factors["pairing"] in ("original", "permuted"), "unsupported binary intervention")
    rng = random.Random(seed)
    strata, orders = defaultdict(list), [0] * len(rows)
    for i, x in enumerate(rows):
        strata[x["source"]].append(i)
    if factors["mapping"] == "balanced":
        for source in sorted(strata):
            members = strata[source]
            rng.shuffle(members)
            for i, index in enumerate(members):
                orders[index] = i % 2
    labels = [x["gold"] for x in rows]
    if factors["pairing"] == "permuted":
        for source in sorted(strata):
            for order in (0, 1):
                ix = [j for j in strata[source] if orders[j] == order]
                ys = [labels[k] for k in ix]
                rng.shuffle(ys)
                for j, y in zip(ix, ys):
                    labels[j] = y
        require(any(y != x["gold"] for x, y in zip(rows, labels)), "permutation left all labels unchanged")
    return list(zip(orders, labels))


def prompt_ids(tok, recipe, row, order):
    limit = recipe["max_length"] - 2

    def encode(text):
        msg = recipe["prompt"].format(mapping=recipe["mappings"][order], text=text)
        return tok.apply_chat_template([dict(role="user", content=msg)], tokenize=True, return_dict=False,
                                       add_generation_prompt=True, enable_thinking=False)
    ids = encode(row["text"])
    if len(ids) <= limit:
        return ids, False
    require(recipe["overflow"] == "truncate_input", "input exceeds limit")
    content = tok.encode(row["text"], add_special_tokens=False)
    while len(ids) > limit:
        content = content[:-max(1, len(ids) - limit)]
        require(content, "the prompt alone exceeds the context allowance")
        ids = encode(tok.decode(content))
    return ids, True


def input_batch(tok, recipe, rows, factors, seed, ab):
    settings = assign(rows, factors, seed)
    examples, lookup = [], {}
    clipped = 0
    for row, (order, polarity) in zip(rows, settings):
        seq, cut = prompt_ids(tok, recipe, row, order)
        clipped += int(cut)
        expected = [ab[polarity ^ order], tok.eos_token_id]
        require(tuple(seq) not in lookup, "duplicate training prompt after tokenization")
        lookup[tuple(seq)] = (row["id"], expected)
        examples.append(dict(input_ids=seq + expected, labels=[-100] * len(seq) + expected))
    return examples, lookup, dict(changed_labels=sum(x["gold"] != y for x, (_, y) in zip(rows, settings)),
                                  reversed=sum(o for o, _ in settings), clipped=clipped,
                                  supervision_sha256=digest(settings))


def option_ids(tok):
    ids = [tok.encode(c, add_special_tokens=False) for c in "AB"]
    require(all(len(x) == 1 for x in ids) and tok.pad_token_id is not None
            and tok.eos_token_id is not None, "check label and padding tokens")
    ab = [x[0] for x in ids]
    require(len(set(ab + [tok.eos_token_id, tok.pad_token_id])) == 4, "ambiguous label or pad tokens")
    return ab


def preflight(root, tok, plan):
    """Check the *actual prompts*, including collisions after truncation, without model inference."""
    sizes = validate_inputs(root)
    cfg = plan["recipe"]
    batch = positive(cfg, "effective_batch")
    total = positive(cfg, "updates") * batch
    require(sizes["train"] >= total, "insufficient distinct training examples")
    require(sizes["dev"] >= positive(cfg, "dev_probe"), "insufficient development examples")
    require("{text}" in cfg["prompt"] and "{mapping}" in cfg["prompt"] and
            len(cfg["mappings"]) == len(set(cfg["mappings"])) == 2, "give two distinct option mappings")
    require(cfg["overflow"] in ("reject", "truncate_input"), "declare input overflow policy")
    require(cfg["max_length"] > 2, "leave room for the prompt")
    require(positive(cfg, "eval_batch") and batch % positive(cfg, "gradient_accumulation") == 0,
            "check evaluation batch and gradient accumulation")
    require(getattr(tok, "chat_template", None), "choose a tokenizer with a supported chat template")
    result = dict(option_ids=option_ids(tok), train_used=total, counts={})
    roles = {}
    for role in SPLITS:
        rows = read_rows(source_path(root, role))
        if role == "evaluation" and "mapping_study" in plan:
            from mapping_report import validate_population
            validate_population(plan["mapping_study"], Counter(row["dataset"] for row in rows))
        used = set()
        clipped = 0
        longest = 0
        for row in rows:
            keys = []
            for order in (0, 1):
                ids, cut = prompt_ids(tok, cfg, row, order)
                require(ids, "empty prompt")
                key = digest(ids)
                keys.append(key)
                require(roles.setdefault(key, role) == role, "tokenized prompt shared across splits")
                used.add(key)
                clipped += int(cut)
                longest = max(longest, len(ids))
            require(keys[0] != keys[1], "both mappings produce the same tokenized instruction")
        result["counts"][role] = dict(rows=len(rows), clipped_prompts=clipped, max_prompt_tokens=longest,
                                      repeated_prompts=2*len(rows)-len(used))
    return result


def adapter_fingerprint(directory):
    """Both the weights and the configuration (including LoRA scaling) affect the scores."""
    filenames = ("adapter_config.json", "adapter_model.safetensors")
    return digest({name: sha(directory / name) for name in filenames})


def score(model, tok, recipe, ab, rows, torch):
    model.eval()
    values = []
    with torch.inference_mode():
        for order in (0, 1):
            for i in range(0, len(rows), recipe["eval_batch"]):
                data = rows[i:i + recipe["eval_batch"]]
                inputs = [prompt_ids(tok, recipe, row, order) for row in data]
                length = max(len(ids) for ids, _ in inputs)
                tokens = [[tok.pad_token_id] * (length-len(ids)) + ids for ids, _ in inputs]
                mask = [[0] * (length-len(ids)) + [1] * len(ids) for ids, _ in inputs]
                mask = torch.tensor(mask, device=model.device)
                pos = (mask.cumsum(dim=1) - 1).clamp_min(0)
                logits = model(input_ids=torch.tensor(tokens, device=model.device), attention_mask=mask,
                               position_ids=pos, use_cache=False, logits_to_keep=1).logits[:, -1, ab]
                require(torch.isfinite(logits).all().item(), "nonfinite evaluation logits")
                for x, (ids, cut), (a, b) in zip(data, inputs, logits.float().cpu().tolist(), strict=True):
                    values.append(dict(id=x["id"] + "/" + str(order), order=order, logits=[a, b],
                                       output=int(b > a) ^ order, clipped=cut, prompt_sha256=digest(ids)))
    return values


def execute(job, out, plan, model_dir):
    import torch
    from datasets import Dataset
    from peft import LoraConfig, PeftModel, get_peft_model
    from transformers import AutoModelForCausalLM, AutoTokenizer, set_seed
    from trl import SFTConfig, SFTTrainer

    recipe = plan["recipe"]
    require(torch.cuda.device_count() == recipe["gpus"] == 1 and torch.cuda.is_bf16_supported(),
            "the example uses one BF16-capable GPU")
    limit = plan["budget"]["max_peak_memory_mib"] * 2**20
    available, total = torch.cuda.mem_get_info()
    require(limit <= available, "insufficient free memory for the reservation")
    torch.cuda.set_per_process_memory_fraction(limit / total)
    require(recipe["optimizer"] == "AdamW" and recipe["precision"] == "bf16" and
            recipe["schedule"] == "constant" and recipe["overflow"] in ("reject", "truncate_input"),
            "unsupported optimization or truncation policy")
    require(plan["metric"] == "accuracy" and plan["direction"] == "higher_is_better",
            "this implementation scores accuracy")
    require("{text}" in recipe["prompt"] and "{mapping}" in recipe["prompt"] and
            len(recipe["mappings"]) == len(set(recipe["mappings"])) == 2, "give two distinct option mappings")
    require(positive(recipe, "eval_batch") and positive(recipe, "dev_probe"), "set evaluation limits")
    batch = recipe["effective_batch"]
    accum = positive(recipe, "gradient_accumulation")
    require(batch % accum == 0, "effective batch must be a multiple of gradient accumulation")
    tok = AutoTokenizer.from_pretrained(model_dir, trust_remote_code=False, local_files_only=True)
    ab = option_ids(tok)

    def load():
        return AutoModelForCausalLM.from_pretrained(model_dir, trust_remote_code=False, local_files_only=True,
                 dtype=torch.bfloat16, device_map={"": "cuda:0"}, attn_implementation="sdpa", use_safetensors=True)

    def release():
        gc.collect()
        torch.cuda.empty_cache()

    def fit(spec, directory, pilot_steps=None):
        seed = spec["seed"]
        set_seed(seed)
        steps = pilot_steps or recipe["updates"]
        rows = read_rows(source_path(Path.cwd(), "train"))[:steps*batch]
        require(len(rows) == steps*batch, "insufficient distinct training examples")
        examples, lookup, detail = input_batch(tok, recipe, rows, spec["factors"], seed, ab)
        model = load()
        if pilot_steps:
            dev = read_rows(source_path(Path.cwd(), "dev"))[:recipe["dev_probe"]]
            before = score(model, tok, recipe, ab, dev, torch)
        model.config.use_cache = False
        model = get_peft_model(model, LoraConfig(**recipe["lora"], bias="none", task_type="CAUSAL_LM"))
        trainable, total_params = model.get_nb_trainable_parameters()
        params = [(n, p) for n, p in model.named_parameters() if p.requires_grad]
        require(0 < trainable < total_params and all("lora_" in n for n, _ in params), "verify LoRA target set")

        def checksum():
            import hashlib
            state = hashlib.sha256()
            for name, weight in params:
                state.update(name.encode())
                state.update(weight.detach().float().cpu().numpy().tobytes())
            return state.hexdigest()

        initial = checksum()
        order, count = [], Counter()

        class CheckedTrainer(SFTTrainer):
            def compute_loss(self, model, inputs, *args, **kwargs):
                if model.training:
                    x, mask, y = [inputs[k].detach() for k in ("input_ids", "attention_mask", "labels")]
                    require(x.shape[1] <= recipe["max_length"] and x.shape[0] <= batch//accum,
                            "unexpected training batch dimensions")
                    count.update(training_tokens=x.numel(), nonpadding=int(mask.sum()), target=int(y.ne(-100).sum()))
                    require(count["training_tokens"] <= steps*batch*recipe["max_length"], "token cap exceeded")
                    for q, m, z in zip(x.tolist(), mask.tolist(), y.tolist(), strict=True):
                        tokens = [v for v, real in zip(q, m) if real]
                        item, labels = lookup[tuple(tokens[:-2])]
                        require(tokens[-2:] == labels == [v for v in z if v != -100], "wrong loss mask or target")
                        order.append(item)
                value = super().compute_loss(model, inputs, *args, **kwargs)
                loss = value[0] if isinstance(value, tuple) else value
                require(torch.isfinite(loss).all().item(), "nonfinite training loss")
                return value

        settings = SFTConfig(output_dir=str(directory / "trainer"), max_steps=steps,
            per_device_train_batch_size=batch//accum, gradient_accumulation_steps=accum, bf16=True, fp16=False,
            learning_rate=recipe["learning_rate"], weight_decay=recipe["weight_decay"], warmup_steps=0,
            optim="adamw_torch", lr_scheduler_type="constant", max_grad_norm=recipe["max_grad_norm"],
            seed=seed, data_seed=seed, save_strategy="no", gradient_checkpointing=False, logging_steps=1,
            logging_strategy="steps", disable_tqdm=True, report_to="none", dataloader_num_workers=0,
            packing=False, max_length=recipe["max_length"], dataset_kwargs={"skip_prepare_dataset": True},
            remove_unused_columns=False)
        trainer = CheckedTrainer(model=model, processing_class=tok, train_dataset=Dataset.from_list(examples), args=settings)
        trainer.train()
        require(trainer.state.global_step == steps and sorted(order) == sorted(x["id"] for x in rows),
                "step count or training coverage differs")
        losses = [r["loss"] for r in trainer.state.log_history if "loss" in r]
        grad = [r["grad_norm"] for r in trainer.state.log_history if "grad_norm" in r]
        require(len(losses) == steps and grad and max(grad) > 0 and
                all(math.isfinite(v) for v in losses + grad) and initial != checksum(), "missing optimizer progress")
        adapter = directory / "adapter"
        model.save_pretrained(adapter, safe_serialization=True)
        result = dict(**detail, **count, arm=spec["arm"], updates=steps, initial_state_sha256=initial,
                      input_order_sha256=digest(order), checkpoint_sha256=adapter_fingerprint(adapter),
                      trainable=trainable, total_params=total_params, losses=losses, gradients=grad)
        if pilot_steps:
            model = trainer.accelerator.unwrap_model(model, keep_fp32_wrapper=False)
            after = score(model, tok, recipe, ab, dev, torch)
            with model.disable_adapter():
                baseline = score(model, tok, recipe, ab, dev, torch)
            require(before == baseline and after != before, "adapter failed the on/off test")
            del trainer, model, params
            release()
            restored = PeftModel.from_pretrained(load(), adapter, is_trainable=False)
            require(score(restored, tok, recipe, ab, dev, torch) == after, "reloaded logits differ")
            result["probe_items"] = len(before)
        return result


    frozen = load_structured(FROZEN)
    fits = schedule(frozen)[1:-1]
    if job["stage"] == "pilot":
        inspected = preflight(Path.cwd(), tok, plan)
        pilots = [t for t in fits if t["seed"] == plan["seeds"][0]]
        steps = plan["overhead"]["pilot_updates"] // len(pilots)
        require(steps > 0, "reserve at least one pilot update per arm")
        trials = []
        for i, task in enumerate(pilots):
            trials.append(fit(task, out / str(i), steps))
            release()
        for key in ("input_order_sha256", "initial_state_sha256"):
            require(len({trial[key] for trial in trials}) == 1, "unmatched pilot")
        require(len({trial["supervision_sha256"] for trial in trials}) == len(trials), "identical treatments")
        result = dict(healthy=True, reload_verified=True, updates=steps * len(pilots), trials=trials, inputs=inspected,
                      training_tokens=sum(t["training_tokens"] for t in trials))
    elif job["stage"] == "fit":
        result = fit(job, out)
    else:
        set_seed(plan["seeds"][0])
        evaluation = read_rows(source_path(Path.cwd(), "evaluation"))
        model = load()
        base = score(model, tok, recipe, ab, evaluation, torch)
        run_id = job["plan_sha256"][:16]
        reference = plan["reference"]
        candidate = plan["candidate"]["name"]
        names = [reference] + [a["name"] for a in plan["ablations"]]
        require(set(names).isdisjoint({"id", "model", "dataset", "run_id", "split", "seed", "output",
            "truncated", "parse_failed", "http_filtered", "input_sha256", "input_clipped", "logits", "gold"}),
            "use unambiguous column names for measured baselines")
        labels = [dict(dataset=x["dataset"], id=x["id"] + "/" + str(o), split=plan["split"], gold=x["gold"],
                       condition=("direct", "reversed")[o], cluster=x["group"]) for o in (0, 1) for x in evaluation]
        label_file = out / "labels.jsonl"
        with label_file.open("x", encoding="utf-8") as h:
            for row in labels:
                h.write(json.dumps(row) + "\n")
        predictions = out / "predictions.jsonl"
        with predictions.open("x", encoding="utf-8") as handle:
            for seed in plan["seeds"]:
                values = {reference: base}
                for task in (t for t in fits if t["seed"] == seed):
                    folder = JOBS / task["job_id"]
                    adapter = folder / "adapter"
                    trace = load_structured(folder / "trace.json")
                    require(adapter_fingerprint(adapter) == trace["checkpoint_sha256"],
                            "checkpoint changed after fit")
                    model = PeftModel.from_pretrained(model, adapter, is_trainable=False)
                    values[task["arm"]] = score(model, tok, recipe, ab, evaluation, torch)
                    model = model.unload()
                    release()
                for i, row in enumerate(labels):
                    require(all(v[i]["prompt_sha256"] == base[i]["prompt_sha256"] and v[i]["id"] == row["id"]
                                for v in values.values()), "unmatched evaluation")
                    pred = dict(id=row["id"], dataset=row["dataset"], model=f"seed-{seed}", seed=seed,
                                split=plan["split"], run_id=run_id, input_sha256=base[i]["prompt_sha256"],
                                input_clipped=base[i]["clipped"], output=values[candidate][i]["output"],
                                truncated=False, parse_failed=False, http_filtered=False,
                                logits={k: v[i]["logits"] for k, v in values.items()})
                    pred.update({k: values[k][i]["output"] for k in names})
                    handle.write(json.dumps(pred, allow_nan=False) + "\n")
        probe = evaluation[:recipe["eval_batch"]]
        require(score(model, tok, recipe, ab, probe, torch) ==
                base[:len(probe)] + base[len(evaluation):len(evaluation) + len(probe)],
                "frozen model changed after unloading adapters")
        result = dict(predictions=str(predictions.relative_to(Path.cwd())), predictions_sha256=sha(predictions),
                      labels=str(label_file.relative_to(Path.cwd())), labels_sha256=sha(label_file), run_id=run_id,
                      output_fields={name: name for name in names} | {candidate: "output"},
                      original_items=len(evaluation), prompts=len(base), clipped=sum(x["clipped"] for x in base))
    return dict(result, peak_memory_mib=torch.cuda.max_memory_allocated() / 2**20, api_calls=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inspect", type=Path)
    parser.add_argument("--spec", type=Path, help="also check tokenization for the planned training recipe")
    parser.add_argument("--request", type=Path)
    parser.add_argument("--trace", type=Path)
    args = parser.parse_args()
    model_dir = Path(os.environ["ACL_MODEL_DIR"]).expanduser().resolve(strict=True)
    if args.inspect:
        info = dict(identity(args.inspect, model_dir), splits=validate_inputs(args.inspect))
        if args.spec:
            from transformers import AutoTokenizer
            tok = AutoTokenizer.from_pretrained(model_dir, trust_remote_code=False, local_files_only=True)
            info["preflight"] = preflight(args.inspect, tok, load_structured(args.spec))
        print(json.dumps(info, indent=2))
        return
    require(not args.spec, "--spec is for --inspect only")
    require(args.request and args.trace, "run through training_run.py")
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1",
                      WANDB_MODE="disabled", TOKENIZERS_PARALLELISM="false")
    job = load_structured(args.request)
    frozen = load_structured(FROZEN)
    plan = frozen["plan"]
    require(job in schedule(frozen), "unexpected job")
    known = identity(Path.cwd(), model_dir)
    for key in ("data_sha256", "base_revision", "evaluator_sha256", "versions"):
        require(plan.get(key) == known[key], f"{key} changed after inspection")
    result = execute(job, args.trace.parent, plan, model_dir)
    write_once(args.trace, dict(job, **result))


if __name__ == "__main__":
    main()
