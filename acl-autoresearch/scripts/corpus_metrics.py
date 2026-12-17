"""Paired replay for non-additive corpus metrics. Recompute on every resampled corpus."""
from collections import defaultdict


def scorer(kind, cfg, gold):
    """Return a per-item sufficient statistic, a corpus-level reducer and the scorer signature."""
    import numpy as np
    if kind == "macro_f1":
        labels = cfg.get("labels")
        if (not isinstance(labels, list) or len(labels) < 2
                or any(type(x) not in (str, int) or not str(x).strip() for x in labels)
                or len(set(labels)) != len(labels) or len({type(x) for x in labels}) > 1):
            raise ValueError("macro_f1 needs a fixed list of distinct, same-type class labels")
        codes = {x: i for i, x in enumerate(labels)}

        def counts(y, yhat):
            if y not in codes or yhat not in codes:
                raise ValueError("class absent from the frozen macro_f1 inventory")
            out = np.zeros((2, len(labels)), dtype=np.int64)
            out[0, codes[y]] += 2 * (y == yhat)
            out[1, codes[y]] += 1
            out[1, codes[yhat]] += 1
            return out

        def reduce(stat):
            num, den = stat
            # Use the same label set even in draws missing a class.
            return float(np.divide(num, den, where=den > 0, out=np.zeros_like(num, dtype=float)).mean())

        return counts, reduce, dict(name="macro_f1", labels=labels, zero_division=0)

    if kind != "sacrebleu":
        raise ValueError("unknown corpus metric")
    try:
        from sacrebleu.metrics import BLEU
    except ImportError as exc:
        raise ValueError("install the pinned sacrebleu package to replay BLEU") from exc
    if cfg.get("tokenizer") not in ("13a", "intl", "none") or any(type(y) is not str for y in gold.values()):
        raise ValueError("sacrebleu requires one text reference per item and tokenizer 13a, intl or none")
    bleu = BLEU(tokenize=cfg["tokenizer"], lowercase=False, effective_order=False, smooth_method="exp")
    bleu.corpus_score(["one two three four"], [["one two three four"]])
    signature = str(bleu.get_signature())
    if signature != cfg.get("signature"):
        raise ValueError(f"declare the exact installed SacreBLEU signature in result_replay.signature: {signature}")

    def counts(y, yhat):
        stats = bleu.corpus_score([yhat], [[y]])
        return np.array([stats.sys_len, stats.ref_len, *stats.counts, *stats.totals], dtype=np.int64)

    def reduce(stat):
        n, r, *ngrams = stat.tolist()
        return BLEU.compute_bleu(ngrams[:4], ngrams[4:], n, r, smooth_method="exp", effective_order=False).score

    return counts, reduce, dict(name="BLEU", signature=signature)


def replay(kind, cfg, gold, responses, clusters, candidate, factor, draws, seed):
    """Compute pooled scores and separate paired intervals per dataset."""
    try:
        import numpy as np
    except ImportError as exc:
        raise ValueError("NumPy is needed for paired corpus-level replay") from exc

    counts, reduce, signature = scorer(kind, cfg, gold)
    baseline = cfg["comparator"]
    # Each entry contributes once to its arm's total. Only the focal comparison
    # needs per-cluster statistics. Never average sentence BLEU or sentence F1.
    totals = {}
    by_dataset = defaultdict(lambda: defaultdict(dict))
    units = defaultdict(int)
    for key, y in gold.items():
        ds, _ = key
        units[ds] += 1
        group = by_dataset[ds][clusters[key]]
        for arm, outputs in responses.items():
            val = counts(y, outputs[key])
            totals[arm] = totals.get(arm, 0) + val
            if arm in (candidate, baseline):
                group[arm] = group.get(arm, 0) + val
    scores = {arm: factor * reduce(stat) for arm, stat in totals.items()}
    detail = {}
    for ds, groups in by_dataset.items():
        n = len(groups)
        if n < 2:
            raise ValueError("need at least two clusters per dataset")
        matrix = np.array([[groups[g][arm] for arm in (candidate, baseline)] for g in sorted(groups, key=str)])

        def difference(pair):
            return factor * (reduce(pair[0]) - reduce(pair[1]))

        rng = np.random.default_rng(seed)
        observed = difference(matrix.sum(axis=0))
        values = np.empty(draws)
        # Resample cluster IDs jointly for both arms. Bound temporary allocations.
        for i in range(draws):
            ix = rng.integers(0, n, size=n)
            values[i] = difference(matrix[ix].sum(axis=0))
        low, high = np.quantile(values, [.025, .975])
        detail[ds] = dict(estimate=observed, low=float(low), high=float(high),
                          n_units=units[ds], n_clusters=n, interval="cluster paired bootstrap", confidence=.95)
    return scores, detail, signature
