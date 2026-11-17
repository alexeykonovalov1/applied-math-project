"""Animate four closest-point reflections across straight and curved mirrors."""

from argparse import ArgumentParser
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FuncAnimation, PillowWriter

from test import reflect_curve


HALF_STEPS = 30


def horizontal_projection(points):
    closest = points.copy()
    closest[:, 1] = 0.25
    return closest


def diagonal_projection(points):
    # Project onto y = x by averaging the two coordinates.
    return np.repeat(points.mean(axis=1, keepdims=True), 2, axis=1)


def sample_points(function, interval, count):
    x = np.linspace(*interval, count)
    return np.column_stack((x, function(x)))


def animate_reflection(name, title, source, mirror, start, closest, output_dir):
    reflected = 2 * closest - start

    fig, ax = plt.subplots(figsize=(6, 6.5), layout="constrained")
    ax.plot(*source.T, color="gray", alpha=0.7, label="Original curve")
    ax.plot(*mirror.T, color="steelblue", label="Mirror")
    dots = ax.scatter(*start.T, s=13, color="darkorange", label="Moving samples")
    ax.update_datalim(reflected)
    ax.autoscale_view()
    ax.set(xlabel="x", ylabel="y", aspect="equal")
    ax.grid(alpha=0.2)
    ax.legend(loc="best")

    def draw_frame(i):
        dots.set_offsets(start + (i / HALF_STEPS) * (closest - start))
        ax.set_title(f"{title}\nStep {i} of {2 * HALF_STEPS}")
        return (dots,)

    animation = FuncAnimation(fig, draw_frame, frames=2 * HALF_STEPS + 1, interval=80)
    animation.save(output_dir / f"{name}.gif", writer=PillowWriter(fps=12.5), dpi=100)

    dots.set_offsets(reflected)
    dots.set_label("Reflected samples")
    ax.set_title(title)
    ax.legend(loc="best")
    fig.savefig(output_dir / f"{name}.png", dpi=160)
    plt.close(fig)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir", type=Path, default=Path.cwd(),
        help="Directory for the generated GIFs and PNGs (defaults to the working directory)",
    )
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    interval = (-2, 2)
    start = sample_points(lambda x: 0.9 + 0.45 * np.sin(2 * x), interval, 121)
    mirror = sample_points(lambda x: np.full_like(x, 0.25), interval, 2)
    animate_reflection(
        "sine_horizontal", "Sine curve across a horizontal mirror",
        start, mirror, start, horizontal_projection(start), args.output_dir,
    )

    start = sample_points(lambda x: 0.25 * x**3 + 0.5, interval, 121)
    mirror = sample_points(lambda x: x, (-2.5, 2.5), 2)
    animate_reflection(
        "cubic_diagonal", "Cubic curve across a diagonal mirror",
        start, mirror, start, diagonal_projection(start), args.output_dir,
    )

    curved_examples = (
        (
            "quadratic_cosine", "Quadratic curve across a cosine mirror",
            lambda x: 0.10 * x**2 + 0.85, lambda x: 0.55 * np.cos(3 * x),
            (-1.8, 1.8), (-2.3, 2.3),
        ),
        (
            "line_quartic", "Line across a quartic mirror",
            lambda x: 0.22 * x + 1.8, lambda x: 0.55 * (x**2 - 1)**2 - 0.5,
            (-1.35, 1.35), (-1.75, 1.75),
        ),
    )
    for name, title, source, mirror, source_range, mirror_range in curved_examples:
        reflections = reflect_curve(
            source, mirror, source_range, mirror_range=mirror_range, source_samples=121,
        )
        animate_reflection(
            name, title, sample_points(source, source_range, 400),
            sample_points(mirror, mirror_range, 400),
            np.array([r.source for r in reflections]),
            np.array([r.mirror for r in reflections]), args.output_dir,
        )


if __name__ == "__main__":
    main()
