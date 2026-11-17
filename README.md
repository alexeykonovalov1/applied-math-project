# Applied Math Project

These demos reflect sampled points across a mirror. For each source point \(P\), they find a closest point \(Q\) on the mirror and plot the reflection \(R = 2Q - P\). The animations show the points moving to the mirror and continuing the same distance past it.

## Run the demos

From the repository root, install the plotting and numerical dependencies.

```sh
python -m pip install numpy scipy matplotlib pillow
```

| Command | Result |
| --- | --- |
| `python test.py --save demo.png` | Static plot of a sinusoidal curve reflected across a parabola. Omit `--save` to open a plot window. |
| `python linear_mirror/exponential.py --output-dir demo-output` | GIF and PNG of an exponential curve reflected across the y-axis. |
| `python squared_mirror/squared.py --output-dir demo-output` | GIF and PNG of a line reflected across a parabola. |

The examples already in the repo are available as [exponential GIF](linear_mirror/exponential_motion.gif), [exponential PNG](linear_mirror/exponential_final.png), [parabola GIF](line_across_parabola.gif), and [parabola PNG](line_across_parabola.png).

The general demo in `test.py` searches a finite mirror interval using a sampled grid and local numerical refinement. A point on the source can have more than one closest point on a curved mirror.
