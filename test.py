"""Reflect a graph across a curved mirror using closest points."""

import sys
from argparse import ArgumentParser
from math import sin
from pathlib import Path

import numpy as np


sys.path.insert(0, str(Path(__file__).resolve().parent / "reflection-lab"))
from reflection_core import Reflection, evaluate, reflect_curve  # noqa: F401

X_RANGE = (-2.0, 2.0)
SOURCE_SAMPLES = 401


def f(x):
    return 1 + 0.15 * sin(2 * x)


def m(x):
    return x * x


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
    ax.scatter(
        [r.reflected[0] for r in images],
        [r.reflected[1] for r in images],
        s=8,
        color="tab:green",
        label="Reflected samples",
    )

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
