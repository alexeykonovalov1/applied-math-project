# Applied Math Project

These demos reflect sampled points across a mirror. For each source point \(P\), they find a closest point \(Q\) on the mirror and plot the reflection \(R = 2Q - P\). The animations show the points moving to the mirror and continuing the same distance past it.

## Try Reflection Lab

[Reflection Lab](reflection-lab/) lets you edit both functions, replay the six examples below and reflect the curves across each other. Scrub to step 30 to see the closest points on the mirror, or jump to step 60 for the final reflection. In the quartic example, hover over each orange ring to inspect one of two equally close mirror points for the central sample. Compare closest-point, all local minima and vertical reflection, or overlay normals and the evolute.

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

All demos and the web app use [the same projection engine](reflection-lab/reflection_core.py). The program in `test.py` also accepts Python callables through `reflect_curve`. Each mirror interval bounds the search by default. A curved mirror can yield several equally close points.

Generated images are ignored by Git. The commands above and below recreate them locally. [Earlier sample renders](https://github.com/alexeykonovalov1/applied-math-project/tree/7202c482f1768196002c37acaf71e204244e33bf) remain available in the project history.

## Four more reflection variations

Run `python reflection_variations.py --output-dir demo-output` to generate a GIF and final PNG for each example. Each animation shows 30 steps to the mirror and 30 steps onward to the reflected positions.

| Source | Mirror | Output name before the file extension |
| --- | --- | --- |
| Sine curve | Horizontal line at 0.25 | `sine_horizontal` |
| Cubic curve | Diagonal line through the origin | `cubic_diagonal` |
| Quadratic curve | Cosine curve | `quadratic_cosine` |
| Line | W-shaped quartic | `line_quartic` |

## Verify the project

After installing the lab requirements, run `python -m unittest discover -s reflection-lab/tests -v` from the repository root. The tests compare all six preset projections with the web solver and check geometry, expression handling, HTTP responses and the app download.
