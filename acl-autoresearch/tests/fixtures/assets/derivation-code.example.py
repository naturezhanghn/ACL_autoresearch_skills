"""Example implementation mapped from derivation D1."""


def squared_gradient(x: float, theta: float) -> float:
    """Return d/dtheta (x - theta)^2."""

    return 2.0 * (theta - x)
