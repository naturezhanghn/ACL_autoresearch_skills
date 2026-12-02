# 统计与日志

## Canonical Stats 文件

写 `<STATS_ROOT>/<idea-id>_stats.json`：

```json
{
  "idea_id": "example",
  "status": "running",
  "started_at": "ISO-8601",
  "updated_at": "ISO-8601",
  "finished_at": null,
  "elapsed_seconds": 0,
  "tokens": {
    "prompt": null,
    "completion": null,
    "total": null,
    "source": "unavailable",
    "estimated": false
  },
  "stages": [],
  "gpu": {
    "devices": [],
    "peak_memory_mib": {},
    "average_utilization_pct": {}
  },
  "artifacts": [],
  "blockers": []
}
```

## Token 统计

- 用户要求精确 token 总量时，在阶段 0 前建立 usage-aware provider wrapper 或导出 usage 日志。没有可行统计路径的运行标记为 blocked，不估算。
- `scripts/token_ledger.py` 是具体路径：`add` 记录一次模型调用，`import-openai` 导入 provider JSONL，`summary --stats <idea>_stats.json` 汇总精确 prompt/completion/total。缺失 usage 写 `null`、`source: "blocked"`，绝不估算。
- 汇总 idea review、文献检索、写作、编码、实验、审稿和修订的全部模型调用。
- 如果无法取得精确值但用户仍要求总量，写 `null`/`blocked` 并停止完成流程；除非用户明确授权估算。
- 永远不要用虚构数字替换缺失 token。

## 时间统计

使用 UTC wall-clock。`elapsed_seconds` 是 idea 工作开始到最终完成的时间差。阶段耗时单独记录。因用户或外部调度暂停时，尽量同时记录 wall time 和 active compute time。

## GPU Telemetry

记录：

- 设备 index/name；
- total/used/peak memory；
- average/peak utilization；
- 外部共驻进程；
- command 和 run ID；
- 持续时长。

用 `scripts/gpu_status.py` 取快照；调度期间把周期性样本保存在 `logs/gpu/`。

## Artifact 清单

记录相对路径：

- 最终 PDF；
- LaTeX source archive；
- code archive；
- data 或获取脚本；
- tables 和 figures；
- experiment logs；
- citation audit；
- mock reviews；
- artifact README。

所有路径相对 idea 目录，或明确标注为同级 stats 目录。

## 三层日志

三层自动化增加结构化证据，但不替代 canonical stats：

```text
logs/metric-loop-*/
  contract_snapshot.json (or config_snapshot.json)
  config_snapshot.json
  loop_state.json
  results.tsv
  handoff.json
  holdout.json
  summary.json
  evals.json
  logs/*-verify.log
  logs/*-guard-*.log

logs/orchestrator-state.json
logs/checkpoints/cycle-*.json
logs/handoff.json

logs/runs/<run_id>.json
logs/stage_evidence.jsonl
logs/integrity_report.json
logs/provider_capabilities.json
logs/budget_report.json
logs/watchdog.json

logs/scientific-regression.yaml
logs/scientific-regression.json

logs/fork-round-*/
  manifest.json
  winner.json
  _briefs/*.md
```

- `results.tsv`：搜索信号和 keep/revert 决策。
- `holdout.json`：独立验收证据，不能作为搜索信号。
- `handoff.json`：循环或 orchestrator 阶段的机器可读输出。
- `orchestrator-state.json`：进度 units、pending verification、plateau 和 hop 结果。
- `runs/<run_id>.json` 区分 `done` 和 `accepted`；`stage_evidence.jsonl` 记录 accepted artifact 和 verdict provenance。
- Integrity、provider、budget、watchdog 报告都是执行 gate，不是论文质量分数。
- `scientific-regression.json`：指标回归和协议不变量变化；`evals.json`：TSV 趋势和平台期诊断。
- `manifest.json`/`winner.json`：分支协议、任务、指标和选中 commit；不等于合并或论文录用。

在 idea stats 中用 `--artifact` 引用这些文件，并保留复现每个 kept/winner 结果所需的 Git SHA。

## 更新协议

每个阶段后、最终回复前运行 `scripts/record_stats.py`。脚本不得静默删除已有字段；多个写入者更新同一 stats 文件时必须串行化，或在锁存在时拒绝写入。
