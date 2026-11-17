"""Reflect a graph across a curved mirror using closest points."""

from argparse import ArgumentParser
from math import isfinite, nan, sin
from typing import NamedTuple

import numpy as np
from scipy.optimize import minimize_scalar


X_RANGE = (-2.0, 2.0)
SOURCE_SAMPLES = 401


def f(x):
    return 1 + 0.15 * sin(2 * x)


def m(x):
    return x * x


class Reflection(NamedTuple):
    source: tuple[float, float]
    mirror: tuple[float, float]
    reflected: tuple[float, float]

    
def evaluate(function, x):
    try:
        return float(function(float(x)))
    except (ValueError, ZeroDivisionError, OverflowError):
        return nan


def reflect_curve(source, mirror, x_range=X_RANGE, *, mirror_range=None,
                  source_samples=SOURCE_SAMPLES, mirror_samples=2001):
    """Return one Reflection per closest mirror point found for each sampled x."""
    if mirror_range is None:
        mirror_range = x_range
    if any(not (isfinite(lo) and isfinite(hi) and lo < hi)
           for lo, hi in (x_range, mirror_range)):
        raise ValueError("Each interval must have finite, increasing endpoints.")
    if source_samples < 2 or mirror_samples < 3:
        raise ValueError("Use at least 2 source samples and 3 mirror samples.")

    grid = np.linspace(*mirror_range, mirror_samples)
    heights = np.array([evaluate(mirror, t) for t in grid])
    if not np.any(np.isfinite(heights)):
        raise ValueError("The mirror has no finite samples in the search interval.")
    step = float(grid[1] - grid[0])
    result = []

    for sample in np.linspace(*x_range, source_samples):
        x = float(sample)
        y = evaluate(source, x)
        if not isfinite(y):
            continue

        p = (x, y)
        if mirror_range[0] <= x <= mirror_range[1] and evaluate(mirror, x) == y:
            result.append(Reflection(p, p, p))
            continue

        def distance_squared(t):
            height = evaluate(mirror, t)
            return (t - x) ** 2 + (height - y) ** 2 if isfinite(height) else np.inf

        # Find candidate minima on the grid, then refine each one.
        distances = (grid - x) ** 2 + (heights - y) ** 2
        distances[~np.isfinite(distances)] = np.inf
        padded = np.pad(distances, 1, constant_values=np.inf)
        local_minima = np.flatnonzero(np.isfinite(distances)
                                     & (distances <= padded[:-2])
                                     & (distances <= padded[2:]))
        candidates = []
        for i in local_minima:
            lo, hi = grid[max(0, i - 1)], grid[min(len(grid) - 1, i + 1)]
            fit = minimize_scalar(distance_squared, bounds=(lo, hi), method="bounded",
                                  options={"xatol": step * 1e-7})
            # Keep the grid point when it is closer, including at an endpoint.
            t = fit.x if fit.success and fit.fun < distances[i] else grid[i]
            candidates.append((float(t), distance_squared(t)))

        if not candidates:
            continue

        best = min(distance for _, distance in candidates)
        tolerance = max(1e-12, best * 1e-9)
        kept = []
        for t, distance in sorted(candidates):
            if distance - best > tolerance or (kept and t - kept[-1] <= step * 1e-4):
                continue
            kept.append(t)
            height = evaluate(mirror, t)
            # Q is the midpoint of P and R, so R = 2Q - P.
            result.append(Reflection(p, (t, height), (2 * t - x, 2 * height - y)))

    return result


def main():
    from matplotlib import pyplot as plt

    parser = ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--save", help="Path to save the plot instead of opening a window")
    args = parser.parse_args()

    images = reflect_curve(f, m)
    xs = np.linspace(*X_RANGE, SOURCE_SAMPLES)
    fig, ax = plt.subplots(figsize=(8, 5), layout="constrained")
    ax.plot(xs, [evaluate(f, x) for x in xs], label="Source f(x)")
    ax.plot(xs, [evaluate(m, x) for x in xs], "--", label="Mirror m(x)")
    ax.scatter([r.reflected[0] for r in images], [r.reflected[1] for r in images],
               s=8, color="tab:green", label="Reflected samples")

    for p, q, r in images:
        if p[0] == xs[len(xs) // 2]:
            ax.plot(*zip(p, q, r), ":o", color="0.3", markersize=4)

    ax.set(xlabel="x", ylabel="y", title="Reflection across a curved mirror", aspect="equal")
    ax.grid(alpha=0.25)
    ax.legend()
    if args.save:
        fig.savefig(args.save, dpi=150)
    else:
        plt.show()


if __name__ == "__main__":
    main()