"""Animate the reflection of a line across a parabola."""

import sys
from argparse import ArgumentParser
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reflection-lab"))
from presets import PRESETS
from reflection_core import reflect_curve


def main():
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation, PillowWriter

    parser = ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path.cwd(),
        help="Directory for the generated GIF and PNG (defaults to the working directory)",
    )
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    preset = next(p for p in PRESETS if p["id"] == "line_across_parabola")
    images = reflect_curve(
        preset["f"],
        preset["g"],
        preset["source"],
        mirror_range=preset["mirror"],
        source_samples=preset["count"],
    )
    start = np.array([r.source for r in images])
    closest = np.array([r.mirror for r in images])

    # Move each dot toward its closest point, then keep going.
    half_steps = 30
    step = (closest - start) / half_steps
    positions = start.copy()
    frames = [positions.copy()]

    for _ in range(2 * half_steps):
        positions += step
        frames.append(positions.copy())

    np.testing.assert_allclose(frames[half_steps], closest, atol=1e-12)

    fig, ax = plt.subplots(figsize=(6, 6.5), layout="constrained")
    u = np.linspace(-2.1, 2.1, 400)
    ax.plot(u, u**2, color="steelblue", label=r"Mirror $y=x^2$")
    ax.plot(*start.T, color="gray", label=r"Original $y=x$")
    dots = ax.scatter(*start.T, s=13, color="darkorange", label="Moving samples")
    ax.set(xlim=(-2.4, 3.4), ylim=(-2.4, 4.2), xlabel="x", ylabel="y")
    ax.set_aspect("equal")
    ax.grid(alpha=0.2)
    ax.legend(loc="lower right")

    def draw_frame(i):
        dots.set_offsets(frames[i])
        ax.set_title(f"Closest-point reflection · step {i} of {len(frames) - 1}")

    animation = FuncAnimation(fig, draw_frame, frames=len(frames), interval=80)
    animation.save(
        args.output_dir / "line_across_parabola.gif",
        writer=PillowWriter(fps=12.5),
    )

    draw_frame(len(frames) - 1)
    dots.set_label("Reflected samples")
    ax.legend(loc="lower right")
    ax.set_title(r"Reflection of $y=x$ across $y=x^2$")
    fig.savefig(args.output_dir / "line_across_parabola.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
