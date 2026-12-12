# Applied Math Project

These demos reflect sampled points across a mirror. For each source point \(P\), they find a closest point \(Q\) on the mirror and plot the reflection \(R = 2Q - P\). The animations show the points moving to the mirror and continuing the same distance past it.

## Try Reflection Lab

[Reflection Lab](reflection-lab/) lets you edit both functions, replay the six examples below and reflect the curves across each other. Scrub to step 30 to see the closest points on the mirror, or jump to step 60 for the final reflection. The quartic example shows how one source point can have two equally close mirror points.

With Python 3.11 or newer, run these commands from the repository root in a virtual environment.

```sh
cd reflection-lab
python -m pip install -r requirements.txt
python app.py
```

Open [http://127.0.0.1:3000](http://127.0.0.1:3000) in your browser. The [app guide](reflection-lab/README.md) covers setup, function syntax, sampling and tests.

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

## Four more reflection variations

Run `python reflection_variations.py --output-dir demo-output` to generate a GIF and final PNG for each example. Each animation shows 30 steps to the mirror and 30 steps onward to the reflected positions.

| Source | Mirror | Closest-point calculation | Examples |
| --- | --- | --- | --- |
| Sine curve | Horizontal line \(y = 0.25\) | Direct projection using \(Q = (x, 0.25)\) | [GIF](variations/sine_horizontal.gif) · [PNG](variations/sine_horizontal.png) |
| Cubic curve | Diagonal line \(y = x\) | Direct projection using the average of the two coordinates | [GIF](variations/cubic_diagonal.gif) · [PNG](variations/cubic_diagonal.png) |
| Quadratic curve | Cosine curve | Numerical search across competing minima in the squared distance | [GIF](variations/quadratic_cosine.gif) · [PNG](variations/quadratic_cosine.png) |
| Line | W-shaped quartic | Numerical search across both sides of the mirror. The center sample has two equally close mirror points and produces two reflected samples. | [GIF](variations/line_quartic.gif) · [PNG](variations/line_quartic.png) |
