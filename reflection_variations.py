"""Animate four closest-point reflections across straight and curved mirrors."""

import sys
from argparse import ArgumentParser
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent / "reflection-lab"))
from presets import PRESETS
from reflection_core import Curve, reflect_curve

HALF_STEPS = 30


def animate_reflection(name, title, source, mirror, closest, output_dir):
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation, PillowWriter

    reflected = 2 * closest - source

    fig, ax = plt.subplots(figsize=(6, 6.5), layout="constrained")
    ax.plot(*source.T, color="gray", alpha=0.7, label="Original curve")
    ax.plot(*mirror.T, color="steelblue", label="Mirror")
    dots = ax.scatter(*source.T, s=13, color="darkorange", label="Moving samples")
    ax.update_datalim(reflected)
    ax.autoscale_view()
    ax.set(xlabel="x", ylabel="y", aspect="equal")
    ax.grid(alpha=0.2)
    ax.legend(loc="best")

    def draw_frame(i):
        dots.set_offsets(source + (i / HALF_STEPS) * (closest - source))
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
        "--output-dir",
        type=Path,
        default=Path.cwd(),
        help="Directory for the generated GIFs and PNGs (defaults to the working directory)",
    )
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    for preset in PRESETS:
        if preset["id"] not in {
            "sine_horizontal",
            "cubic_diagonal",
            "quadratic_cosine",
            "line_quartic",
        }:
            continue
        images = reflect_curve(
            preset["f"],
            preset["g"],
            preset["source"],
            mirror_range=preset["mirror"],
            source_samples=preset["count"],
        )
        source = np.array([r.source for r in images])
        mirror = np.column_stack(Curve(preset["g"], preset["mirror"], "g").points(400))
        animate_reflection(
            preset["id"],
            preset["name"],
            source,
            mirror,
            np.array([r.mirror for r in images]),
            args.output_dir,
        )


if __name__ == "__main__":
    main()
