# GPU 编排与共驻任务

目标是尽量利用所有可用 GPU，同时尊重其他人的负载，绝不终止他们的进程。默认目标利用率 85%，但真实 workload 和共驻策略优先。

## 先观测

```bash
python3 scripts/gpu_status.py --json
```

记录：

- 所有可见 GPU，不只 0/1；
- 每张卡的 total/used/free memory；
- 利用率；
- 进程用户、PID、命令和估算显存；
- 共驻进程是 yielding 还是 fixed。

`gpu_plan.py` 只规划，不启动或终止进程。执行前检查它的建议。

## 共驻策略

- **yielding**：邻居在我们任务启动时会释放 CUDA context。按接近满容量规划，并在 telemetry 中确认它确实退让。
- **fixed**：邻居长期占用显存。预留其内存，与它共跑我们的任务；不要杀进程。
- **未知**：先保守预留，跑小 smoke test，观察 OOM 和利用率；不要假设。

## 利用率

不能因为一个作业结束就让可用 GPU 空闲。准备：

- shard 队列；
- baseline 队列；
- ablation 队列；
- evaluation 队列；
- 小模型或离线分析任务作为填空。

不要制造无意义 busywork；每个排队任务都必须服务 evidence plan。

## 分片与预算

多卡运行要记录：

- 使用的 GPU；
- 每卡显存上限；
- shard 划分；
- 全局 batch 与 per-device batch；
- 是否 DDP/FSDP/单进程多卡；
- seed；
- 峰值显存和平均/峰值利用率。

## 失败处理

OOM 时先降低我们自己的分配、batch、sequence length 或并行度；不要终止邻居。记录失败命令、显存、设备和重试策略。重复 OOM 是 blocker，不是隐藏失败的借口。

## 日志

把周期性 GPU 快照保存到 `logs/gpu/`。最终 stats 记录设备、峰值显存、平均利用率、运行时长和产物路径。无法取得 telemetry 时标记 `unavailable`，不要填 0。
