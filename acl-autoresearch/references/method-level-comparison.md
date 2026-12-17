# Method-level comparison for research controllers

Read this reference when the paper's contribution is a research controller,
agent architecture, routing rule, verification scheduler, or human-in-the-loop
workflow. Use it with [the experiment contract](scientific-control-plane.md).
A fixed-menu ranking study can test one component. It cannot establish that a
complete research method produces better research.

## Define the controlled contribution

State the method as a policy over actions in a research state:

```text
state = task graph + visible evidence + remaining resources
action = draft, run, verify, refine, prune, request expert, defer, stop
reward = independently verified scientific utility
```

The resource vector contains compute, model spending, verification checks,
human minutes, elapsed time, and any field-specific resource that can bind.
Reserve and charge failed jobs, cancelled speculative work, repair attempts,
and waiting time. A method cannot receive more of one component because another
component is cheap unless that exchange rate is fixed for every arm.

The task brief fixes the question, parent system, admissible edits, permissions,
metric or proof obligation, evidence gate, and sealed validation data. The
controller cannot edit the metric, gate, protected data, or its own permissions.
An executable validator produces the primary outcome. An LLM judge or reviewer
can request evidence, flag inconsistency, or rank candidates; it cannot be the
sole certificate of success.

## Compare complete methods

For an end-to-end controller claim, the primary study compares complete
methods on the same task instances and execution substrate. Use that
substrate's actual baselines rather than inventing only weak variants.

Typical arms are:

- iterative action--observation execution, such as ReAct;
- strong-model-only refinement;
- staged or progressive tree search;
- fixed draft--patch--refine with no adaptive routing or recursion;
- the proposed controller with the same model tiers and tools;
- the proposed controller with a nonzero but fixed expert allocation.

The methods share the model registry, tool versions, data, sandbox, retry
rules, validator and resource prices. A strong-model call consumes more of the
same monetary or compute budget than a fast call. Each method may decide how
those resources are used. A separate expert arm uses real experts with a
pre-approved reversible decision interface. Do not use an LLM persona as
substitute evidence about human attention.

## Choose tasks, blocks, and budgets

Use independent executable micro-research projects as experimental units.
Each supplies a question, parent, code or data, admissible changes, an
objective outcome, a pre-registered evidence gate and withheld validation.
Tasks may come from a public benchmark or from independently curated projects.
Do not count cells, branches or repeated prompts from one task as independent
tasks.

Stratify by domain and baseline difficulty. Pair the same task copy and seed
across arms, then randomize arm assignment within blocks. A development set
fixes prices, thresholds and implementation. The withheld set is opened once
after the arms and analysis are frozen. Determine task count from development
variance and a declared minimum effect; do not choose it after observing the
confirmatory result.

Pre-register one primary resource point. Cost curves can explain marginal
returns, but do not replace that point after inspecting outcomes. If an arm
exceeds the deadline, its unfinished result remains charged.

## Endpoints and hypothesis

For task \(i\) and method \(M\), define verified utility \(U_i(M)\) in the task's
fixed unit. A positive result earns its measured utility only after passing the
evidence gate. A correctly established null result earns only the utility
declared in advance for that task. Record false certification, verified
completion, discarded work, cost per verified result, expert minutes and
deadline status before aggregating.

The primary contrast is mean utility at the fixed resource vector, with an
interval that respects task-level pairing and repeated seeds. The selected
material-effect threshold is fixed before the confirmatory run. Secondary
cost and reliability curves use the same denominator and preserved failures.
Define the multiple-contrast rule before comparing several arms.

ADPR-like mechanism ablations remove expert patching, recursion, speculative
overlap or learned routing one at a time under the same resource vector. An
ablation with a matched proposal menu isolates that mechanism; it is not the
end-to-end comparison.

## Mathematical objects do not replace the comparison

The controller value is

\[
V_b(s)=\max_{a:\,c(a)\leq b}
\left\{r(s,a)+\mathbb E[V_{b-c(a)}(s')\mid s,a]\right\}.
\]

Hard componentwise limits remain constraints; a learned one-step score is a
surrogate. A result earns credit only after its validator passes. If a claim
requires component tests with true-null set \(\mathcal N\) from a family of at
most \(m\) tests, allocating \(\alpha/m\) to each component controls false
rejection by

\[
\Pr(\text{any false rejection})
\leq \sum_{j\in\mathcal N}\Pr(p_j\leq\alpha/m\mid H_{0j})
\leq |\mathcal N|\alpha/m\leq\alpha.
\]

Count every validation environment in \(m\). Requiring two tests does not
remove the second false-positive opportunity. A query-level test must be valid
before the union bound applies, and shared implementation errors are not
covered.

For a probe that consumes \(p\) verification slots, evaluate

\[
\mathbb E_{O\mid\mathcal F}
\left[\max_{S\in\mathcal S_{k-p}}\sum_{i\in S}\mu_i(O)\right]
-
\max_{S\in\mathcal S_k}\sum_{i\in S}\mu_i .
\]

This expected change in the optimal queue depends on the observation
distribution and the maximum; lower average prediction error need not make a
probe valuable. A completed fixed-menu comparison can bound post-probe value
by perfect information. It does not cover a probe that creates actions,
changes outcomes, repairs several descendants, or informs later rounds.

For reusable downstream work, start speculatively only when

\[
(\hat p-u)B-(1-\hat p+u)W>0
\]

and every resource check still passes. Here \(B\) is the value of early
completion after acceptance, \(W\) is unrecoverable rejection cost and
\(u\geq0\) is an uncertainty adjustment. Report real overlap in wall time;
an offline threshold replay does not establish speedup.

An expert action changes the continuation state. Its value is the difference
between the expert branch and the best feasible machine action after charging
expert minutes and other consumed resources. Randomize such actions only on
reversible, approved decision cards. When one observation affects siblings,
fork the full connected component so access to evidence is randomized rather
than copied into every counting unit.

## Integration with existing research systems

Open implementations provide reusable control interfaces: fixed budgets with
keep/revert, staged trees, durable node traces, action--observation separation,
provenance bindings, blind comparative review and cost-aware human escalation.
Read the implementation and cite the specific released artifact when adapting
one. Do not treat successful execution, many branches, a review score or an
accepted paper as head-to-head evidence for the control rule.

## Status contract

Use the following states:

- `NOT_RUN`: fixtures and protocol exist; report all outcome cells as empty.
- `PILOT`: component or interface tests exist; make no complete-method claim.
- `RUNNING`: assignments and spending are logged; keep outcomes sealed.
- `COMPLETE`: every scheduled arm has results or a recorded failure, the
  validator is independent, and the primary analysis follows the frozen plan.

If a required arm cannot be run, leave that arm empty and narrow the claim. Do
not replace missing expert time with a model role, replace a withheld task
with a selected branch, or fill a planned table with a component pilot.
