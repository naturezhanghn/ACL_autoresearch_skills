# Plan the comparisons and their cost together

Use this worksheet for a study where access to labels, screening, search or unequal computation could explain a gain. Use it before the [framework run](training-and-resources.md). Keep the resulting plan and its hash alongside the study protocol. The worksheet compares the declared numbers. It cannot inspect access logs or enforce a time limit.

## Choose the strongest rival

See the [BANKING77 experiment](label-budget-example.md) for a case in which the same weak supervision helped at a fixed split and lost to an intact competitor given all the same clean labels.

| Question | First comparator | What would change the claim? |
|---|---|---|
| Does the new component help? | A tuned, usable version without it, under the same access and search policy | A gain only over a destructive shuffle leaves practical benefit unresolved. |
| Does validation hide extra supervision? | Give a simple comparator the same labeled pool for training. Freeze its settings or cross-validate within that pool. Also compare on the same original split. | If direct training matches the proposed system, discuss how the labels were allocated. A difference between allocation policies cannot isolate the effect of one component. |
| Does pretraining help? | Compare direct training, extra supervised updates and scrambled pretraining, sharing the initial parameters. | Extra updates or easier targets may explain a gain. Show active tokens, repeated examples and measured time. |
| Does more inference help? | Same examples, context, sampling settings, tools and total draws. Include one pass, a matched sham and the full intervention. | Count **all** attempts. Show quality at fixed tokens, latency and draws. A best-of-many result depends on access to the selector. |
| Is this faster or cheaper? | Compare first-use and repeated-use cost on the same hardware and quality target. | Price preparation, reward or judge calls, tuning, storage, transfers, evaluation, retries and failed jobs. State when one method crosses the other or remains worse. |

## Run the worksheet

Check that a feasible budget is informative. For one independent correctness pair per item, the [paired accuracy planner](../../acl-paper-figures/references/paired-accuracy-budget.md) checks the evaluation grid against expected discordances, multiple primary contrasts and cost. For clustered data, corpus metrics and training variability simulate the actual study. Keep the prospective assumptions distinct from measured results.

From the installed `acl-autoresearch` directory, run this example in a new project. Substitute a JSON plan for YAML if PyYAML is unavailable.

```bash
mkdir -p "$PROJECT/logs"
cp -n assets/comparison-budget.example.yaml "$PROJECT/comparison.yaml"
# Edit the private copy, then run this before any study job.
python scripts/compare_resources.py --plan "$PROJECT/comparison.yaml" \
  > "$PROJECT/logs/comparison-preflight.json"
```

Check the process exit status. An exit code of 3 blocks a declared match or limit, or signals invalid input. On exit 0 read every `differences` entry, listed as candidate then comparator, even for a passed check. For each comparison decide which remaining differences are part of the intervention and which are confounds. Mark the primary contrast in the research plan. Record the printed `plan_sha256` independently before collecting outcomes.

- **Gold access.** Assign a public alias to each disjoint labeled pool. List all uses under `train`, `validation` and `screening`, including examples shown to prompt authors or selection judges. Split a partially shared pool into its disjoint pieces. The checker counts the union once within each arm and once across the whole study. Match `pools` for identical access or the three role fields for identical allocation. Matching only `unique_labels` allows different examples. Verify source ID hashes and disjointness in the [split audit](population.md). Final outcomes stay inaccessible until evaluation.
- **Search.** Count all tried configurations, including discarded prompts, checkpoint selection and manual retries that influenced a decision. Zero means a prespecified setting with no selection. Explain how configurations were chosen. A matched trial count does not equalize information from prior research. `manual_examples` counts inspections including repeats. Record paid or volunteered expert time in minutes, including screening and adjudication. Avoid pretending unknown effort was zero.
- **Work.** Enter totals across seeds, trials and stages. `training_slots` counts padded positions. Optional fields include `nonpad_tokens`, `supervised_tokens`, `weak_examples`, `unlabeled_examples`, `cpu_seconds`, `api_calls`, `input_tokens`, `output_tokens` and `cost_usd`. Declare the same columns in `common` and override the values that differ under each arm. Keep counts as nonnegative integers and continuous measurements to six decimals. Use ceiling rounding when reserving uncertain quantities. Define the unit separately for each cost, including repeat evaluations and rollouts.
- **Shared costs.** Enter genuinely shared charges once in `shared`. Unlisted shared charges default to zero. GPU seconds sum preparation, fit and evaluation across devices. Include loading and teardown. `limits` constrain specified study totals. Work per arm is reserved separately. Use [the launch guard](training-and-resources.md#plan-before-running-a-framework) and a client or scheduler for memory, concurrency, timeouts and prospective reservations.
- **Differences.** A named comparison must state its purpose. Select the fields to match exactly under `match`. Leave it empty only for a descriptive reference and give the reason. Include the work units the claim relies on. Equal ceilings on runtime are different from equal work. Test every important interaction or qualify the conclusion. Results remain conditional on the selected populations and training seeds.

The [illustrative plan](../assets/comparison-budget.example.yaml) has 56 unique labeled units, 32 manual inspections and 9 tuning trials across arms. Four trained systems have 240 updates each. Five evaluations at 600 cases use 3,000 cases in total, with repeated items across conditions. GPU reservations sum to 1,770 seconds, including 30 shared. These are teaching values. Select project-specific numbers using the actual loader, device and allocation.

## Reconcile after measurement

Set `REGISTERED_SHA256` from the prior record. Create `observed.json` with two keys, `arms` and `shared`. The former maps each original arm alias directly to its cost mapping. Every mapping including `shared` must contain **all** cost fields in `common`, including measured zeroes. Derive them from actual job logs. No observed field inherits a planned value.

```bash
python scripts/compare_resources.py --plan "$PROJECT/comparison.yaml" \
  --expected-sha256 "$REGISTERED_SHA256" --observed "$PROJECT/logs/observed.json" \
  > "$PROJECT/logs/comparison-audit.json"
```

The audit rechecks matches, per-arm ceilings, shared costs and study limits. An overrun in one arm cannot be offset by saving elsewhere. Gold access remains the registered declaration. Check actual access, pool membership, tuning histories and failures against independent records. If these changed, report the deviation and suspend the original matched claim. Never loosen a frozen limit after seeing the results.

## 中文示例

假设有 32 条训练标签、16 条验证标签、8 条人工筛查记录，三批互不重叠。完整方法加弱标签，第一条基线保持训练和验证划分，拿掉弱标签。第二条基线把 16 条验证标签并入训练，使用预先固定的超参数。它能回答同样的标注投入有没有更简单的用法。第三组在同一来源内打乱弱标签，检查信号是否来自配对。最后报告未经拟合的原始模型。

先把标注池、每组搜索次数和算力上限写进表格。启动前记录哈希，结束后从各组日志汇总实际开销。假如完整方法只赢了打乱组，论文只能报告它对配对的依赖。若直接训练表现更好，就报告标签分配这一边界条件。若样本区间很宽，继续陈述不确定性。
