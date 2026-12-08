# Derivation report

## Problem

Define a scalar objective and its derivative.

## Assumptions

- A1: the objective is differentiable on the declared domain.

## Symbols

- `x`: input.
- `theta`: model parameter.

## Derivation

`L(theta) = (x - theta)^2`, so `dL/dtheta = 2(theta - x)`.

## Formula-code mapping

`D1` maps to `derivation-code.example.py` (function `squared_gradient`).

## Checks

The symbolic, gradient, boundary, and limit checks are in `checks.json`.

## Failure conditions

A finite-difference disagreement beyond tolerance falsifies the implemented
gradient.

## Paper placement

The objective is in Method; the full derivation is in Appendix A.
