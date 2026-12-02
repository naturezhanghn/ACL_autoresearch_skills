# 科学控制面

这是 ACL 版的 Karpathy-style autoresearch 与 Goal/Scope/Metric/Verify/Guard 循环。控制面决定什么可以运行、证据如何跨阶段移动；它不决定论文是否可发表。

修改 `experiment_contract.py`、`metric_loop.py`、`acl_orchestrator.py`、`worktree_lab.py`、`scientific_regression.py` 或 `evals_analyzer.py` 前阅读。

## 1. 四类信号必须分离

```text
search signal      用于选择下一次原子改动的 dev metric
guard signal       测试、泄漏、split、evaluator 和协议检查
acceptance signal  写论文 claim 用的冻结 held-out/test 证据
human decision     投稿、部署和外部 stakeholder 批准
```

搜索指标改善不是论文结果；Guard 通过不是泛化证明；holdout 分数不是投稿许可。orchestrator 的 `DONE` 只表示内部 pipeline 没有剩余 unit，不代表 ARR submission ready。

## 2. 统一契约

从 `assets/experiment-contract.example.yaml` 开始：

```yaml
goal: improve held-out robustness
scope:
  - code/train.py
  - code/model.py
search_metric: dev_macro_f1
acceptance_metric: heldout_macro_f1
direction: higher_is_better
verify: python code/evaluate.py --split dev --json
guard:
  - pytest -q tests/
  - python code/check_split.py
  - python code/check_evaluator_hash.py
holdout_verify: python code/evaluate.py --split test --json
success_predicate: heldout_macro_f1 >= 0.60 after independent verification
iterations: 12
min_delta: 0.002
metric_regex: '"metric"\s*:\s*([-+0-9.eE]+)'
forks: 4
guided_fraction: 0.5
```

`metric` 是 `search_metric` 的旧别名。新契约使用 `search_metric`。`guard` 可以是单条命令或列表；每个 guard 都通过才能 keep。

验证和规范化：

```bash
python3 scripts/experiment_contract.py validate \
  --contract experiment-contract.yaml --require-holdout
python3 scripts/experiment_contract.py normalize \
  --contract experiment-contract.yaml \
  --output logs/contract_snapshot.json \
  --require-holdout
```

安全检查拒绝危险 Git/shell 操作和 credential-like literal；它是 guardrail，不是安全沙箱。

## 3. 阶段 Pipeline

```text
idea_review
→ data_gate
→ pilot
→ experiment
→ analysis
→ paper_gate
→ citation_audit
→ independent_review
→ submission_prep
```

Orchestrator 增加：

```text
success_predicate  明确完成定义
predicate_status   pending / met / not_met / not_applicable
units_remaining    可检查 gap counter，不是质量分
pending_verify     搜索证据尚未通过独立验收
checkpoints/       每 cycle 状态快照
handoff.json       下一阶段机器可读交接
```

创建状态：

```bash
python3 scripts/acl_orchestrator.py init \
  --contract experiment-contract.yaml \
  --state logs/orchestrator-state.json \
  --idea-dir .
python3 scripts/acl_orchestrator.py next-hop \
  --state logs/orchestrator-state.json
```

`plan` 用于 dry-run archetype、pipeline、success predicate 和人工门。搜索循环 keep 后用 `record --pending-verify`，下一 hop 为 `verify`，直到记录 held-out/对抗证据。存在 predicate 时，`DONE` 还要求 `predicate_status: met`。

## 4. 实验循环

`metric_loop.py` 是唯一允许在循环内提交实验代码改动的层：

```text
一个 Scope 内改动
→ commit
→ Verify
→ Guard list
→ 只有超过 min_delta 的真实提升才 keep
→ 其他全部 revert
→ results.tsv + handoff.json
```

循环要求干净 Git 仓库并拒绝 Scope 外改动。失败候选通过 `git revert` 保留历史，不 rewrite。`finalize` 只运行一次 `holdout_verify` 并清除 loop 自己的 pending verify；ACL orchestrator 仍可要求独立验证 hop。

循环后：

```bash
python3 scripts/evals_analyzer.py analyze \
  --tsv <run-dir>/results.tsv \
  --plateau-window 5 \
  --output <run-dir>/evals.json
```

Analyzer 报告 status counts、best iteration、plateau length、anomalies 和 `CONTINUE/FORK_OR_STOP/STOP`；它不生成论文 claim。

## 5. Fork-and-Flush

创建分支前先 `worktree_lab.py schedule`：

```bash
python3 scripts/worktree_lab.py schedule \
  --iterations 30 --current-iteration 10 \
  --last-fork-iteration 0 --iterations-since-keep 0
```

预算 >=12 时在 33%/66% 触发；更小预算在 50% 触发；连续 5 次无 keep 可提前触发。分支预算约总预算 6%，最少 2 次迭代。manifest 记录 split hash、evaluator hash、seed、总预算、分支预算和 trigger。

```bash
python3 scripts/worktree_lab.py create \
  --repo . --root logs/fork-round-01 \
  --base <incumbent-commit> \
  --count 4 --guided-fraction 0.5 \
  --iteration-budget 30 --round-trigger scheduled \
  --split-hash "$(sha256sum data/splits.json | cut -d' ' -f1)" \
  --evaluator-hash "$(sha256sum code/evaluate.py | cut -d' ' -f1)" \
  --seed 13 \
  --goal "improve held-out macro-F1" \
  --metric heldout_macro_f1 --direction higher_is_better \
  --assignment "typed token routing" \
  --assignment "retrieval auxiliary objective"
```

所有分支使用同一冻结 split、evaluator、seed policy、stop rule 和 budget。Random 分支只拿到任务和 artifact；guided 分支各拿到一个具体实验。分支不能看 test/holdout label、其他分支分数或 leader 隐藏推理。

脚本创建 worktree 和候选记录，不 spawn agent、不 merge winner、不 push、不删除。合并 winner 是主 agent 的显式动作。

## 6. 科学回归

候选存在后运行 `scientific_regression.py compare`。Spec 示例：

```yaml
direction: higher_is_better
metrics:
  heldout_macro_f1:
    baseline: 0.612
    candidate: 0.628
    min_delta: 0.002
  exact_match:
    baseline: 0.441
    candidate: 0.441
invariants:
  split_hash:
    baseline: "sha256:..."
    candidate: "sha256:..."
  evaluator_hash:
    baseline: "sha256:..."
    candidate: "sha256:..."
  test_leakage:
    baseline: false
    candidate: false
```

返回：

- `STABLE`：没有 metric 越过回归容差，协议不变量未变；
- `REVISE`：metric 回归或协议不变量改变；
- `REVISE` 返回非零退出码，CI 或调用方可阻断。

`STABLE` 仍不是论文录用，只说明 measured candidate 没有破坏冻结比较。

## 7. Handoff 与人工门

`metric_loop` 和 `acl_orchestrator` 写 `handoff.json`。下游命令读取 artifact，不从聊天记忆重建状态。

长多阶段运行使用 `references/run-control.md` 和 `scripts/run_state.py` 作为权威的 `done/accepted` ledger。Orchestrator 选择下一个证据缺口；run-control state 记录该缺口是否真的被接受。

最终 `submission_prep` 永远人工门。ARR service contributor、作者身份、领域/法律 review、引用核验和最终 PDF 都是外部责任。不得把 orchestrator `DONE` 转成自动投稿。
