# 研究运行控制

长任务启动、恢复或接受阶段前阅读。本控制面专门处理大型自主科研系统反复出现的失败：跳过阶段、执行者自审“完成”、假 GT/代理 GT、provider/CLI 漂移、成本失控、长时间卡死和输出覆盖。

## 1. 两种完成状态

```text
pending → running → done
                    ├─→ accepted
                    └─→ failed / blocked
skipped
```

- `done`：执行者写完了声明的 artifact。
- `accepted`：独立确定性、跨家族或人工 gate 接受了它。
- `failed` / `blocked`：没完成或证据无效。
- `skipped`：该阶段不适用。

`done` 是执行事实，不是质量判断。`accepted` 必须有：

- 非空 `verdict_id`；
- 具名 reviewer 或 verifier；
- `reviewer_kind ∈ {cross_family, deterministic, human}`；
- 可检查的 artifact/trace。

同家族模型可以产生 provisional review，但不能把阶段标成 accepted。没有独立 reviewer 时，保持 `done` 并记录 blocker。

## 2. 可恢复状态

```bash
python3 scripts/run_state.py start \
  --state logs/runs/run-001.json --root . --run-id run-001 \
  --phases "idea_review,data_gate,pilot,experiment,analysis,paper_gate,citation_audit,independent_review,submission_prep"
```

记录执行：

```bash
python3 scripts/run_state.py set \
  --state logs/runs/run-001.json --phase idea_review \
  --status done --artifact logs/idea_review_round_1.md
```

记录接受：

```bash
python3 scripts/run_state.py accept \
  --state logs/runs/run-001.json --phase idea_review \
  --verdict-id "trace:idea-review-001" \
  --reviewer "hardened-reviewer" \
  --reviewer-kind cross_family \
  --trace logs/traces/idea-review-001.json
```

恢复：

```bash
python3 scripts/run_state.py resume --state logs/runs/run-001.json
```

`done` 但未 accepted 的阶段恢复时必须重新审计，不能静默带过。

## 3. 阶段证据门

```bash
python3 scripts/stage_gate.py record \
  --evidence logs/stage_evidence.jsonl \
  --phase idea_review \
  --artifact logs/idea_review_round_1.md \
  --verdict PASS \
  --reviewer "hardened-reviewer" \
  --reviewer-kind cross_family \
  --verdict-id "trace:idea-review-001"
```

检查：

```bash
python3 scripts/stage_gate.py check \
  --state logs/runs/run-001.json \
  --evidence logs/stage_evidence.jsonl \
  --review-phases "idea_review,independent_review"
```

缺少 evidence、artifact、phase，或 verdict 不是 PASS，都会 `BLOCKED`。完整外观的报告不能覆盖这个 gate。

## 4. 阻塞与非阻塞 checkpoint

默认 `auto_proceed: true`。普通选择 checkpoint 只报告、记录、同一 turn 继续，不能实现成“问一下，用户沉默就继续”。turn 结束后，沉默不能恢复流程。

只有显式阻塞点可以停：

- 超预算；
- 伦理/数据许可未解决；
- 不可逆操作；
- 用户明确要求阻塞。

由 `run_state.py start --blocking-checkpoints` 记录。

## 5. 实验完整性门

`scripts/experiment_integrity.py` 检查：

```yaml
eval_script: code/evaluate.py
split_file: data/splits.json
ground_truth:
  source_type: dataset_label
  path: data/test.jsonl
  field: label
metrics:
  - name: macro_f1
    result_file: results/main.json
    json_path: macro_f1
```

规则：

- `dataset_label`、`real_gt`、`human_annotation` 是合法 GT 来源。
- `model_output`、`prediction`、`pseudo_gt`、reference-model output 不能作为 GT。
- `synthetic_proxy` 只有显式标注并说明理由时可用；它仍不是 GT fidelity。
- 结果文件和 metric path 必须存在且为有限数值。
- metric 名称应在 eval script 中出现；找不到时给 warning，动态 wiring 必须另行核验。

## 6. Provider 能力探测

不要静默回退默认 provider 或昂贵 reviewer。先检查：

```bash
python3 scripts/provider_probe.py check \
  --config providers.yaml --output logs/provider_capabilities.json
```

静态检查 type、URL、model、环境变量 key 和 required capabilities。`--live` 会发送最小 chat/JSON 请求，可能消耗 token，只在预算允许时使用。能力不满足时 `BLOCKED`，不能静默换 provider。

## 7. 预算门

```yaml
max_total_tokens: 40000000
max_cost_usd: 100
max_gpu_hours: 80
max_reviewer_calls: 12
warn_fraction: 0.8
```

```bash
python3 scripts/budget_guard.py check \
  --budget budget.yaml --usage logs/usage.json \
  --output logs/budget_report.json
```

达到阈值 `WARN`，超过限制 `BLOCKED`。预算报告是执行约束，不是论文质量判断。

## 8. Watchdog

```bash
python3 scripts/run_state.py heartbeat --state logs/runs/run-001.json
python3 scripts/watchdog.py check \
  --state logs/runs/run-001.json --stale-seconds 1800
```

`STALE` 只表示“需要唤醒或检查”，不表示工作好或坏。watchdog 可以推动停滞任务，但不能接受阶段。

## 9. 路由与 skill 表面

保持这个 ACL 工作流是一个 owning skill，使用本地 references/scripts。不要为了模仿大型命令目录，把每个阶段都拆成隐式可发现的独立 skill。

- 主 workflow 可隐式发现。
- 阶段 helper 放在本 skill 的 scripts/references 内。
- 未来若拆成独立 skill，workflow-only 阶段应通过 `agents/openai.yaml` 设为 explicit-only。

这样能减少路由污染和意外昂贵 reviewer 调用。

## 10. 写作边界

完整性错误、被拒绝的 claim、provisional verdict 和预算警告属于日志/gate artifact，不要复制到论文每一段。最终 prose 按 `prose-quality.md` 只在必要时写真实 scope 和 Limitations，不写防御性免责声明。
