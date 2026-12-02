# GPU Orchestration and Co-Residency

Use all GPUs made available by the user, not a hard-coded two-GPU subset. Co-resident
workloads are respected and never killed. The default objective is to keep every usable
device busy with useful work while preserving the safety reserve.

## 1. Inspect Before Launch

Run the bundled status tool:

```bash
python scripts/gpu_status.py --format json
```

Then build a launch plan that classifies each neighbor and computes per-GPU capacity.
Omit `--devices` to use every visible GPU, or pass an explicit subset for a deliberate
site restriction:

```bash
python scripts/gpu_plan.py --entrypoint code/train.py --output logs/gpu/plan.json
```

`gpu_plan.py` only plans; it never launches or terminates a process. Execute the suggested
command yourself and verify the result with telemetry.

Also inspect:

```bash
nvidia-smi
nvidia-smi --query-compute-apps=pid,process_name,used_memory --format=csv
```

Record total memory, used memory, free memory, utilization, and process ownership. Do not modify another user's job.
The plan must identify the full visible device set, not only devices 0 and 1. Record
which devices are free, partially occupied, or excluded for a documented reason.

## 2. Co-Resident Policy

First classify the neighbor, because the correct policy differs:

- **Yielding neighbor** (e.g. `gpu_busy.py`, which releases its CUDA context when it
  detects another GPU process and resumes after idle): it is not a fixed occupant. Plan
  near-full capacity on that GPU and let it back off; confirm via telemetry that it
  released before scaling up. Capping ourselves to a small fraction here wastes the GPU.
- **Fixed occupant** (a job that keeps its memory regardless): coexist with a reserve and
  cap only our allocation.

`gpu_plan.py` makes this distinction per GPU by process name and UUID; use
`--neighbor-policy full_if_yields` or `--assume-yield` only when the neighbor is known to yield.

When a fixed user process occupies part of a GPU but leaves capacity:

1. Leave at least a configurable reserve, default 2 GiB, beyond the external process.
2. Cap our process with per-process memory fraction, batch size, gradient accumulation, or sequence length.
3. Launch our job on the partially occupied GPU as well as the free GPU.
4. If an OOM occurs, reduce only our allocation and restart our process. Never restart or terminate the external job.
5. If memory is insufficient for the full model, use a smaller model, sharding, gradient checkpointing, or CPU offload before declaring the GPU unavailable.

Keep a launch queue so a worker finishing does not strand the rest of the device:
small evaluations, baselines, ablations, or the next shard should be ready to start on
the same GPU. Never manufacture busywork; every queued job must serve the evidence plan.

Example for a multi-GPU host (apply the fraction per planned shared device):

```python
import torch

device = torch.cuda.current_device()
if device_is_shared:
    torch.cuda.set_per_process_memory_fraction(0.55, device=device)
```

Set `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` when supported.

## 3. Launch Topology

Prefer:

1. distributed data parallel across all planned GPUs when the code supports it;
2. independent workers over a shared experiment queue when DDP is not appropriate;
3. one main training job plus one evaluation/ablation job per GPU;
4. smaller concurrent jobs only when memory and I/O allow.

Typical visibility:

```bash
CUDA_VISIBLE_DEVICES=<planned-device-list> <command>
```

Typical distributed launch when supported:

```bash
torchrun --nproc_per_node=<gpu-count> <entrypoint>
```

## 4. Saturation Policy

Set a configurable target, default 85% average SM utilization for compute-heavy phases
on every planned device. The target is a utilization objective, not a reason to run
irrelevant work.

Sample GPU utilization every 5-10 seconds. If any planned compute device remains below
target for three minutes:

- increase batch size or worker count within memory headroom;
- launch an additional independent shard, baseline, or ablation;
- increase dataloader workers if CPU is not the bottleneck;
- move small evaluation jobs onto the underused device;
- verify that the model is not blocked by I/O, CPU preprocessing, or poor batch utilization.

If the device is genuinely unavailable or external occupancy prevents saturation,
record the limit and exclude it from the saturation claim. Do not leave a usable device
idle without a documented reason; idle capacity is a resource and evidence-loss risk.

## 5. Memory Safety

- Keep at least 2 GiB or 10% free on shared GPUs unless the user specifies otherwise.
- Never allocate the full remaining memory immediately.
- Use adaptive batch search: start conservative, increase while utilization is below target and memory headroom remains.
- Save telemetry before and during each large run.

## 6. Required Evidence

For every major run record:

```text
run_id:
command:
environment:
GPU indices:
peak memory per GPU:
average utilization per GPU:
wall time:
throughput:
exit status:
artifact path:
```

Store under `logs/gpu/` and link the run ID in the experiment report.
