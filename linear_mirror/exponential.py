"""Animate the reflection of an exponential curve across the y-axis."""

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

    preset = next(p for p in PRESETS if p["id"] == "exponential")
    images = reflect_curve(
        preset["f"],
        preset["g"],
        preset["source"],
        mirror_range=preset["mirror"],
        source_samples=preset["count"],
    )
    start = np.array([r.source for r in images])
    closest = np.array([r.mirror for r in images])

    # Give each dot a step that takes it to the mirror in 30 moves.
    half_steps = 30
    step = (closest - start) / half_steps
    positions = start.copy()
    frames = [positions.copy()]

    # Keep moving in the same direction after reaching the mirror.
    for _ in range(2 * half_steps):
        positions += step
        frames.append(positions.copy())

    # Check where the dots actually landed.
    np.testing.assert_allclose(frames[half_steps], closest, atol=1e-12)
    final = frames[-1]
    np.testing.assert_allclose(final[:, 1], np.exp(-final[:, 0]))

    fig, ax = plt.subplots(figsize=(5, 6), layout="constrained")
    ax.plot(*start.T, color="steelblue", alpha=0.5, label="Original curve")
    ax.axvline(0, color="gray", label="Mirror (y-axis)")
    dots = ax.scatter(*frames[0].T, s=14, color="darkorange", label="Moving samples")
    ax.set(xlim=(-1.85, 1.85), ylim=(0, 5.2), xlabel="x", ylabel="y")
    ax.set_aspect("equal")
    ax.grid(alpha=0.2)
    ax.legend(loc="upper center")

    def draw_frame(i):
        dots.set_offsets(frames[i])
        ax.set_title(f"Closest-point reflection — step {i} of {len(frames) - 1}")
        return (dots,)

    animation = FuncAnimation(fig, draw_frame, frames=len(frames), interval=80)
    animation.save(
        args.output_dir / "exponential_motion.gif",
        writer=PillowWriter(fps=12.5),
        dpi=100,
    )

    draw_frame(len(frames) - 1)
    dots.set_label("Reflected samples")
    ax.legend(loc="upper center")
    ax.set_title(f"Reflected samples after {len(frames) - 1} steps")
    fig.savefig(args.output_dir / "exponential_final.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
