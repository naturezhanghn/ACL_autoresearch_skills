# FinDecouple / RC-3D: Worked Case

The page counts below are case-specific; the appendix length is not a project
floor. The body must still pass the exact 8-page long-paper gate.

## Setup

- Pool: FinQA test (1,147) + ConvFinQA dev (1,490) = 2,637 items, 376 report IDs.
- Six checkpoints across five families: Qwen3-4B, Qwen4-Max,
  DeepSeek-V4.1-Flash, Kimi-K3.1-Pro, GPT-6-Astra, GLM-5.2.
- Decision: direct answer / two executed programs / bounded repair / abstain.
- Calibration: report-group conformal risk control (CRC) on wrong-returned
  answers, alpha=0.20.
- Body: 8 pages; appendix: 12 pages; 35 references.

## Headline

- RC-3D: 85.5% report-macro coverage at 17.3% group risk.
- Single-program: 84.6% / 17.3%.
- Paired coverage gain: +0.9 points, 95% CI [-1.7, +3.5] — crosses zero.
- Model-dependent: Qwen3 +4.1, DeepSeek +2.1, Kimi +3.8; Qwen4-Max -0.1,
  GPT-6-Astra -2.5, GLM-5.2 -1.8.

## Where it helps

- Disagreement subset: both programs execute and direct/executed answers are not
  all equal. N=3,433.
- Full vs single: 246 wins / 167 losses, exact McNemar p<0.001.
- 4/6 models individually significant; Qwen4-Max and GLM-5.2 trade coverage for
  lower selective risk.
- Subset coverage 52.8% vs 51.2%; subset selective risk 37.2% vs 39.7%.
- Group-macro coverage difference +1.1 points, fold CI [-4.0, +6.2] — the
  item-level gain does not become a precise group-macro gain.

## Cost

- Full: 3.18 calls, 85.5% coverage, 26.9 coverage/call.
- Single: 2.00 calls, 84.6%, 42.3.
- No-repair: 3.00 calls, 86.2%, 28.7.
- Break-even lambda: 0.0074 coverage points per call; the extra 1.18 calls buy
  0.92 coverage points.

## CRC variants

- Global: 85.5% coverage, 17.3% group risk; FinQA subgroup 20.0%.
- Max-source: 78.1% coverage, 14.7% group risk; FinQA 16.8%; costs 7.4 points.
- Per-source Bonferroni: 29.0% coverage, 4.6% group risk; too conservative.
- Selective-risk CRC: 63.4% coverage, 14.3% selective risk; weak models collapse.

## Repair

- Returned repair: 0.52% of items.
- Improved < worsened in all six models.
- Repair head has the worst Brier score.
- Value is harm avoidance, not coverage; unguarded repair group risk 26.0%.

## Diagnostics that changed the paper

1. **Max-head identity**: the no-repair selector is algebraically "max action-head
   probability + CRC"; expose it as the acceptance-conditioned baseline instead
   of building a duplicate.
2. **Same-checkpoint dependence**: the two programs are independent samples, not
   statistically independent; state it. Cross-model dual programs are the next
   API experiment.
3. **Subgroup CRC**: the global guarantee is not a subgroup certificate;
   max-source fixes FinQA at a coverage cost.
4. **Cost**: the full policy is a targeted risk-control choice, not a
   cost-efficient default.
5. **Framing**: protocol + measurement + where-it-helps is defensible; a uniform
   method win is not.

## Engineering pitfalls

- Repair was generated before empty-response fill, leaving stale candidates;
  re-generate on final initial outputs.
- `cap_excluded` used a hardcoded cap; use per-row `max_tokens` +
  `finish_reason`.
- Full-width appendix `table*` floats drifted; flush with `\clearpage` and use
  single-column floats for small tables.
- GPT Image config parsing read the `令牌`/JSON key, not the updated `API Key：`
  line; override `GPTIMAGE2_API_KEY`/`GPTIMAGE2_BASE_URL`.
- Duplicate paper PDFs accumulated; keep one deliverable and back up the rest.

## Final build pattern

- 23 pages total; body 8; references p9; appendix p12–23 (12 pages).
- SHA recorded; claim/citation/appendix/math/strict gates PASS.
- One canonical PDF; source/table zips rebuilt.
