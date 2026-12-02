# Worktree Lab：Fork-and-Flush 研究

`scripts/worktree_lab.py` 为并行 fresh-context 实验准备隔离 Git worktree。它只管理 Git 拓扑和 manifest；agent 必须提供 fresh-context worker，并保证分支不共享私有推理或评估集。

## 何时使用

- 指标循环进入平台期；
- pilot 需要多个真正不同的实现；
- 算力允许并行；
- 每个分支都能在同一冻结协议下评估。

不要用它并行最终论文写作、引用审计或人工批准门。

## 创建轮次

先判断是否到期：

```bash
python3 scripts/worktree_lab.py schedule \
  --iterations 30 \
  --current-iteration 10 \
  --last-fork-iteration 0 \
  --iterations-since-keep 0
```

预算 >=12 时在 33%/66% 触发；预算更小时在 50% 触发；连续 5 次无 keep 可提前触发。分支预算约为总预算 6%，最少 2 次迭代。

最佳证据状态不是 `HEAD` 时传 `--base <incumbent-commit>`。不要因为某个未验证候选是最新 commit 就从它 fork。

```bash
python3 scripts/worktree_lab.py create \
  --repo /path/to/repo \
  --root logs/fork-round-01 \
  --count 4 \
  --guided-fraction 0.5 \
  --iteration-budget 30 \
  --round-trigger scheduled \
  --split-hash "$SPLIT_HASH" \
  --evaluator-hash "$EVALUATOR_HASH" \
  --seed 13 \
  --assignment "replace scalar pooling with typed token routing" \
  --assignment "add an auxiliary retrieval objective" \
  --goal "improve held-out macro-F1" \
  --metric "heldout_macro_f1" \
  --direction higher_is_better
```

输出：

```text
fork-round-01/
├── manifest.json
├── _briefs/
│   ├── branch-01.md
│   └── ...
├── branch-01/
├── branch-02/
└── ...
```

默认一半 guided、一半 random。Random 只收到任务和仓库 artifact；guided 每个收到一个具体实验。Manifest 记录 split hash、evaluator hash、seed、总预算、分支预算和触发方式；缺这些字段只能算手工探索，不是验收证据。

## Worker 契约

每个分支启动 fresh agent context，提供：

- brief 路径；
- worktree 路径；
- 冻结数据 split 和评估命令；
- incumbent metric 和 results TSV；
- 分支本地迭代预算。

不要提供：

- leader 的旧假设或计划；
- 其他分支的隐藏推理；
- 用于调参的 test/holdout 数据；
- production credentials。

worker 在 worktree 内运行 `metric_loop.py`，然后记录：

```bash
python3 scripts/worktree_lab.py record \
  --manifest logs/fork-round-01/manifest.json \
  --branch-id branch-01 \
  --metric 0.684 \
  --commit <best-kept-commit> \
  --status keep \
  --notes "two keeps; Guard passed"
```

## 选择

```bash
python3 scripts/worktree_lab.py select \
  --manifest logs/fork-round-01/manifest.json
```

选择写 `winner.json`，不自动 merge/delete。主 agent 或人工确认评估条件一致后，才显式合并 winning commits。

## 强制等价检查

比较分支前：

- 相同 baseline commit；
- 相同 train/dev/test 或 held-out split；
- 相同 seed 和 evaluation script；
- 相同 model/data budget；
- 相同 stop rule；
- 相同 Guard；
- manifest 记录相同 split/evaluator hash；
- 没有分支修改 evaluator；
- 分支在最终选择前看不到其他分支分数。

不满足就标 `blocked`，不能参与选择。

## 安全

helper 从不 push、publish、deploy、merge 或删除 worktree。Git 分支和 worktree 只有在单独明确清理决定后才可删除。最终论文和投稿始终需要人工确认。
