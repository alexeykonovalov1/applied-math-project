# Reflection Lab

An interactive workspace based on [alexeykonovalov1/applied-math-project](https://github.com/alexeykonovalov1/applied-math-project/tree/2ec4f4a83237117b65ce6b3f78b42ec254664b9a). The solver uses NumPy and SciPy on a FastAPI server. The browser uses Plotly.js for the graph and animates the returned points locally.

## Start locally

Use Python 3.11 or newer. From the extracted reflection-lab directory, run these commands.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

For Windows PowerShell, replace the activation line with `.venv\Scripts\Activate.ps1`. Open [localhost on port 3000](http://127.0.0.1:3000) in your browser. Press Ctrl+C in the terminal to stop the server. The graph library, fonts and icons are bundled for offline use after installation.

Run the numerical tests from the same directory with `python -m unittest discover -s tests -v`.

## Working with functions

Select any of the six examples or edit both fields. The graph updates after a short pause. Reset restores the last selected example, including its sample intervals. Mutual reflection adds the reverse calculation in purple.

* Use `x`, numbers, `pi`, `e`, `tau`, parentheses and the operators `+ - * / ^`. Both `x^2` and `x**2` work. Implicit products like `2x` and `0.55cos(3x)` work too.
* Functions include sin, cos, tan, asin, acos, atan, sinh, cosh, tanh, sqrt, cbrt, abs, exp, log, ln, log2, log10, floor and ceil. Angles use radians. Log and ln are natural logs.
* For a vertical mirror enter `x = 0` or another numeric constant after the equals sign. Its sampling interval corresponds to y.
* Use Plot bounds, pan or zoom to adjust the visible region. Both axes have equal scale. The home icon restores the initial framing. Auto fit includes all sampled points. On steep functions the initial view can crop distant values for legibility.
* Sampling settings change the number of source points and the intervals used for projection. Each direction uses the same count. The reverse direction takes its source samples from the mirror interval.
* Play starts or resumes the animation. Use the previous and next buttons for the start and the full static view. All points uses 60 steps and a nominal delay of 80 ms at 1×. At step 30 every point reaches the mirror. Point by point reveals one result at a time with the current path indicated by a dotted segment.
* Click legend entries to hide traces. Export saves a PNG or SVG of the current view. The CSV contains all source, mirror and final reflected coordinates in both enabled directions, regardless of playback progress or zoom.

## Mathematical method

For each source sample P = (x, f(x)), minimize (t − x)² + (g(t) − f(x))². The closest point Q = (t, g(t)) is the midpoint of P and R, so R = 2Q − P. The solver stores a row for each distinct tied minimum. In the quartic example the central point has two such images. The animated position at step i is P + (i/30)(Q − P).

The general solver in reflection.py follows test.py from the linked project. It examines 2,001 mirror positions, refines candidate minima with bounded SciPy minimization, compares endpoints and retains distances within max(10⁻¹², best squared distance × 10⁻⁹). This is a finite numerical search. Features finer than the grid can be missed. Narrow the sampling interval to inspect a feature. The six examples use the same source counts and functions as the Python demos.

The original special projections apply to the whole mirror. A numerical constant, the diagonal x and a vertical line use direct projections. For x across x² the program finds real roots of 2u³ + (1 − 2x)u − x = 0 and chooses the nearest point as in squared_mirror/squared.py. For these cases the mirror interval controls the displayed segment and reverse sampling.

The parser restricts expressions to real arithmetic and the listed functions. The solver skips nonfinite samples and values outside ±10¹⁰⁰. The graph breaks at detected poles or undefined samples. Discontinuity detection is numerical. Extremely oscillatory or large expressions can reach a computation limit and cause a prompt to simplify the expression or narrow the interval.

## Files

- app.py provides the web service, JSON routes and source download.
- presets.py contains project equations and sampling ranges.
- expressions.py implements a restricted expression grammar.
- reflection.py contains projection, curve sampling and gap detection.
- static/ contains the interface, playback and plot exports.
- tests/test_reflection.py checks projection, ties, endpoints, domain problems and input syntax.

Bundled third-party assets are Plotly.js Basic 4.3.1 (MIT), Inter and JetBrains Mono (SIL Open Font License). Their license files are in static/vendor.
