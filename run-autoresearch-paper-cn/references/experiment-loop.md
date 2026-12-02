# 有界 ACL 实验指标循环

用于一个可量化实验子目标：实现方法、提高有效指标、减少错误数或改进经过验证的代理指标。它是 Karpathy “约束 + 指标 + 快速验证”循环的 ACL 版本。

循环不能决定论文是否可发表，只排序局部改动。`holdout_verify`、独立分析和人工 review 决定最终证据是否成立。

## 必需配置

```yaml
goal: improve_dev_macro_f1
scope:
  - code/train.py
  - code/model.py
  - configs/**
search_metric: dev_macro_f1
acceptance_metric: test_macro_f1
direction: higher_is_better
verify: python code/evaluate.py --split dev --json
guard:
  - pytest -q tests/
  - python code/check_split.py
  - python code/check_evaluator_hash.py
holdout_verify: python code/evaluate.py --split test --json
success_predicate: test_macro_f1 >= 0.60 after independent verification
iterations: 15
min_delta: 0.002
metric_regex: '"metric"\s*:\s*([-+0-9.eE]+)'
command_timeout_sec: 1800
forks: 4
guided_fraction: 0.5
```

- `metric` 是 `search_metric` 的兼容别名。
- `scope` 对所有 tracked/untracked 改动生效。
- `verify` 必须输出一个有限数值。
- 每个 `guard` 命令都必须 exit 0 才能 keep。
- `holdout_verify` 是验收证据，不能用于选择改动。
- `min_delta` 过滤噪声级“提升”。
- 候选与当前指标持平时，只有 agent 能证明更简单时才保留；helper 本身只保留超过 `min_delta` 的提升。

示例见 `assets/experiment-loop.example.yaml`。先运行 `scripts/experiment_contract.py validate --require-holdout`。初始化 baseline 前提交配置，或把配置放在 Git 仓库外；`init` 会拒绝 dirty working tree。

## 命令

```bash
python3 scripts/metric_loop.py init \
  --config experiment-loop.yaml \
  --run-dir logs/metric-loop-001
```

agent 做一次 Scope 内改动后：

```bash
python3 scripts/metric_loop.py run-iteration \
  --run-dir logs/metric-loop-001 \
  --description "add a regularized pair scorer"
```

`run-iteration` 会：

1. 拒绝 Scope 外改动；
2. 用 `experiment:` message 提交当前改动；
3. 运行 Verify 和可选 Guard；
4. 解析 metric；
5. 只有超过 `min_delta` 才 keep；
6. crash、guard failure、metric error 或非提升全部 revert。

循环结束后再做独立 holdout：

```bash
python3 scripts/metric_loop.py finalize --run-dir logs/metric-loop-001
python3 scripts/metric_loop.py summary --run-dir logs/metric-loop-001
python3 scripts/evals_analyzer.py analyze --tsv logs/metric-loop-001/results.tsv
```

## 输出

```text
logs/metric-loop-001/
├── config_snapshot.json
├── loop_state.json
├── results.tsv
├── handoff.json
├── holdout.json
├── summary.json
└── logs/
    ├── iteration-000-verify.log
    ├── iteration-001-verify.log
    ├── iteration-001-guard-1.log
    └── holdout-verify.log
```

TSV 保留 baseline、metric、delta、guard、status、commit、description、elapsed time 和 exit code。失败实验通过 `git revert` 保留在历史中；不要用 `git reset --hard` 重写历史。

## 验收边界

search metric 只用于选择下一步。论文 claim 前必须：

- 在 held-out 或新对抗 workload 上重跑；
- 单独验证最终改动；
- 在相同预算下比较最强基线；
- 用 `scientific_regression.py compare` 比较 baseline 与冻结 split/evaluator hash；
- 更新 evidence matrix 和 claim-to-result 链接；
- 记录 token、wall-clock、GPU 和 artifact provenance。

dev 指标提升不是论文 claim；Guard 通过不代表所有行为保持；holdout 分数不代表通用能力。
