# Mathematical verification report

## Symbols

All equation symbols are defined in the derivation symbol table.

## Assumptions

A1 is explicit and tested by the gradient check.

## Formula-Code

D1 is implemented by `squared_gradient`.

## Symbolic and numeric checks

`checks.json` contains symbolic, numeric, gradient, boundary, monotonicity, and
limit results.

## Boundary and degenerate cases

The zero-residual boundary returns zero.

## Complexity

The example uses a constant-time gradient expression.

## Cross-section consistency

The same symbols are used in Method and Appendix A.

## Claim Map

The derivation is linked to the relevant claim evidence.

## Experiment-level verification

The controlled scalar observation gives the predicted zero-residual gradient.
The saved observation and run ID are linked in the derivation contract.

## Residual risks

The finite check set is not a general proof; the proof remains in the Appendix.
