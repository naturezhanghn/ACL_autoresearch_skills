# ACL 研究编排器

`scripts/acl_orchestrator.py` 是 ACL 论文工作流上方的确定性状态层。它不运行实验、不改代码、不写 prose；只分类目标、提出 pipeline、记录 hop 结果并追踪剩余证据单元。

## ACL Archetype

| Archetype | 触发示例 | Pipeline |
|---|---|---|
| `idea-to-paper` | 新 idea、研究计划、完整论文 | idea_review → data_gate → pilot → experiment → analysis → paper_gate → citation_audit → independent_review → submission_prep |
| `pilot` | 可行性、smoke test | data_gate → pilot → experiment → analysis |
| `baseline-repro` | 复现 baseline | baseline → debug → fix → regression → experiment |
| `experiment-blocked` | 实验失败、bug、crash | debug → fix → regression → experiment → analysis |
| `paper-ready` | 把结果变成论文、mock review | paper_gate → citation_audit → independent_review → submission_prep |
| `citation-audit` | 引用、BibTeX、claim 支持 | citation_audit → paper_gate → independent_review → submission_prep |
| `submission-ready` | ARR、camera-ready、合规 | paper_gate → citation_audit → submission_prep |

`idea_review`、`data_gate`、`submission_prep` 是人工门。编排器只能提出，不能自动批准。

## 命令

```bash
python3 scripts/acl_orchestrator.py plan \
  --goal "turn the calibration idea into an ACL long paper" \
  --success-predicate "held-out evidence and all paper gates recorded"

python3 scripts/acl_orchestrator.py init \
  --contract logs/contract_snapshot.json \
  --idea-dir /path/to/idea \
  --success-predicate "held-out evidence and all paper gates recorded" \
  --state logs/orchestrator-state.json

python3 scripts/acl_orchestrator.py next-hop --state logs/orchestrator-state.json
```

完成一个 hop 后：

```bash
python3 scripts/acl_orchestrator.py record \
  --state logs/orchestrator-state.json \
  --outcome progressed \
  --units-remaining 8 \
  --artifact reviews/idea_review_round_1.md \
  --notes "closest-work boundary and pilot route accepted"
```

高影响指标结果只通过搜索信号时，用 `--pending-verify`；下一个 hop 变为 `verify`。只有记录 held-out/对抗证据后才用 `--verify-complete`。

```bash
python3 scripts/acl_orchestrator.py record \
  --state logs/orchestrator-state.json \
  --hop verify \
  --outcome progressed \
  --verify-complete \
  --units-remaining 5 \
  --artifact logs/holdout.json
```

存在 `success_predicate` 时，`predicate_status` 仍为 `pending` 或 `not_met` 就不能进入 `DONE`。记录通过：

```bash
python3 scripts/acl_orchestrator.py record \
  --state logs/orchestrator-state.json \
  --hop verify \
  --outcome progressed \
  --units-remaining 0 \
  --verify-complete \
  --predicate-met \
  --artifact logs/holdout.json
```

```bash
python3 scripts/acl_orchestrator.py verdict --state logs/orchestrator-state.json
python3 scripts/acl_orchestrator.py status --state logs/orchestrator-state.json
```

## Units Remaining

`units_remaining` 是进度计数器，不是论文质量分数。合理计数：

- 缺必需 baseline 或 ablation：各 +1；
- 缺必需结果表/图：各 +1；
- 未解决的 claim-to-source 引用：各 +1；
- paper/ARR gate 失败：各 +1；
- 缺 held-out 验证：+1。

不要直接优化这个数字，只在检查 artifact 后更新。没有 artifact 的突然下降是危险信号。

状态还包含 `success_predicate`、`predicate_status`、`pending_verify`、checkpoint 和同级 `handoff.json`。下游命令应读取 handoff，而不是从聊天历史重建状态。

## 平台期与 Fork

最近五个 numeric units 持平或更差时，`verdict` 返回 `FORK`。两轮 fork 无进展后返回 `PLATEAU`。连续 `unknown` 返回 `BLOCKED`。默认硬上限 50 cycles。

`FORK` 是使用 `references/worktree-lab.md` 的请求，不是合并或推送权限。

## 停止状态

- `DONE`：pipeline 完成且最后一个 numeric unit 为 0；
- `VERIFY`：独立验收仍待完成；
- `FORK`：允许一轮 fork-and-flush；
- `PLATEAU`：停止并报告未解决缺口；
- `BLOCKED`：状态损坏/未知或没有可行下一步；
- `CEILING`：cycle 预算耗尽。

`DONE` 不是投稿决定。最终投稿仍需当前 ARR checklist、独立 review 和人工批准。`plan` 是 dry-run，不写状态；`init` 才把确认后的 pipeline 和 success predicate 持久化。
