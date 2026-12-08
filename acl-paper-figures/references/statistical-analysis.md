# Data Analysis and Statistical Contract

State the chain first: research question -> meaning of a raw row -> independent unit -> estimator -> interval/test -> figure/table -> claim. Inputs may be CSV, TSV, or JSON object arrays. Never present a smoke-test subset as a full experiment. Save complete split coverage; every legal exclusion needs a rule, count, and reason.

## Estimators and Independent Units

- `mean`: one record per independent unit per group; output the equal-weight unit mean. A unit can be a training seed, a subject, or a pre-aggregated report; do not treat multiple questions inside one report as independent. Duplicate units are an error.
- `paired`: two methods in a group must have exactly the same unit set and one value per method/unit; output treatment minus baseline. Aggregate within a unit first. Macro averaging and sample weighting are different estimators and are not interchangeable.
- Both modes report a percentile bootstrap at the requested confidence level. Resample the input unit, default 2,000 draws and seed 2027. Reject intervals with fewer than two units; small-seed intervals need cautious interpretation. This tool does not run p-values, multiple comparisons, or hierarchical bootstrap; implement those separately and save the code.
- `reliability`: each unique case has `score` in [0,1] and `correct` in {0,1}; equal-width bins output count, accuracy, mean confidence, and sample-weighted ECE. Empty bins stay null; filter `count > 0` before plotting and record the number dropped. This is descriptive and does not establish independence.
- `risk-coverage`: same input; scan thresholds from high to low and process tied scores as a block. Output `coverage=accepted/N`, `risk=wrong/accepted`, and `wrong_returned_rate=wrong/N`; never mix the names. Risk at zero coverage is undefined, not zero. Plot only achievable operating points, not a fake continuous interpolation.
- `confusion`: declare the full label set; output every truth x prediction cell including zeros. `row_total` is the normalization denominator; a missing truth class has rate null. Unknown labels or duplicate cases are rejected.

## Reproducible Commands

Output JSON and `.receipt.json` with column mapping, unit description, input/output SHA-256, seed, resampling count, and version. Do not filter missing pairs silently or tune thresholds on the test set. Evaluate a release policy after freezing on dev/calibration; mark test threshold scans as diagnostic, not deployment results. Put grouped dependence, calibration bias, coverage limits, and interval limitations in the caption or method.
