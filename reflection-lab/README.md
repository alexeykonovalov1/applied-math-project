# Reflection Lab

Explore how a sampled curve reflects across a line or another curve. Each orange point is the image of a source point P through a mirror point Q. Drag the timeline to step 30 to see the mirror points, then to step 60 to see the final images R = 2Q − P.

## Start locally

Use Python 3.11 or newer. Run these commands from the `reflection-lab` directory in the repository or the extracted app ZIP.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

On Windows PowerShell use `.venv\Scripts\Activate.ps1` for activation. Open [localhost on port 3000](http://127.0.0.1:3000). Press Ctrl+C to stop the server. Plotly.js comes from the installed Plotly Python package. The app serves it, the fonts and the icons locally, so the graph works offline after installation.

Run `python -m unittest discover -s tests -v` from the same directory. The standalone ZIP omits the repository demos, so their integration tests are skipped there.

## Explore the geometry

* **Closest point** minimizes the distance from P to the mirror. Try *Line across quartic*. Rings mark multiple closest images of one source sample. Hover over each to see the segment P–Q–R and the distance from P to Q.
* **All normals** includes the other local distance minima detected in the search interval. This can reveal additional branches. Stationary maxima are excluded.
* **Vertical** gives R = (x, 2g(x) − f(x)). It needs two functions of x. With clamping enabled, points outside the mirror interval are skipped because they have no mirror point at the same x.
* **Mutual reflection** repeats the selected calculation with the curves and their sampling intervals exchanged. The reverse images are purple.
* **Sample normals** shows a sparse set of complete segments. **Evolute** traces the centres of curvature Q + (1 + g′²)(−g′, 1)/g″ where defined. A straight line has no finite evolute.
* **Clamp mirror to interval** in Sampling settings is on by default. Squares mark points forced to an endpoint by the interval. Their segments need not be perpendicular. Turning clamping off projects onto full lines and quadratics and extends the numerical search beyond the displayed segment.
* **Refine sharp turns** is on in the browser. The sample count is a starting count. Up to four rounds add samples near sharp bends and changes in the number of images, with a limit of three times the starting count or 2,001 source positions, whichever is smaller. Each position may have several images.

## Enter functions

Use numbers, x, pi, e, tau, parentheses and the operators `+ - * / ^`. Both `x^2` and `x**2` work. Try `2x`, `0.55cos(3x)` or `(x+1)(x-1)`. The supported functions are sin, cos, tan, asin, acos, atan, sinh, cosh, tanh, sqrt, cbrt, abs, exp, log, ln, log2, log10, floor and ceil. Angles use radians. Log and ln are natural logs.

Enter `x = 0` or another numeric constant after the equals sign for a vertical line. Its interval corresponds to y. Reset restores the selected preset, sampling options and playback.

## View, replay and export

Pan, zoom or edit Plot bounds to change the view. The axes have equal scale by default. Unlock the aspect ratio to scale them independently. Home restores the initial framing and Auto fit includes all sampled images. Changing a function preserves a manual view. Click a legend item to hide or restore its traces.

All points uses 60 steps at a nominal 80 ms per step at 1×. Point by point reveals one image at a time with the current path indicated by a dotted segment. Export saves the current plot as PNG or SVG. CSV includes the complete source, mirror and reflected coordinates plus endpoint and tie flags for each enabled direction, independent of zoom and playback.

## Numerical method and limits

[expressions.py](expressions.py) restricts input to an allowlisted mathematical syntax tree. It folds constant subexpressions and propagates values and first and second derivatives by the chain rule. Expressions are limited to 160 characters and 125 tree nodes. Constant exponents must be within ±1024. The evaluator skips undefined or nonfinite results and magnitudes above 10¹⁰⁰.

[reflection_core.py](reflection_core.py) handles projection for the app and demos. For P = (x, y), it minimizes (t − x)² + (g(t) − y)². Affine mirrors use direct projection. For a quadratic, the derivative is cubic. Its turning points separate the intervals that can contain minima. Other mirrors start with a vectorized 2,001-point grid and refine curved chords. The solver collapses equal-distance runs and brackets local minima. Brent's method solves (t − x) + (g(t) − y)g′(t) = 0. At corners or discontinuities, finite differences and bounded distance minimization provide fallbacks.

Ties use Euclidean distances within max(10⁻⁹, 10⁻⁶ times the smallest distance). Mirror points within 10⁻⁹ of one another are merged. [reflection.py](reflection.py) matches neighbouring feet into paths, breaking at detected poles, missing samples and large jumps.

The numerical search is finite even with clamping off. Its padding uses sampled vertical separation and is capped at 10⁸. Narrow features, isolated points and rapid oscillations can be missed. At a jump the closest distance may only be approached from one side. Numerical results there approximate that limit. Narrow the sampling intervals if a calculation exceeds 15,500 candidate refinements per direction.

## HTTP API

[app.py](app.py) serves the UI, `GET /api/presets`, `POST /api/reflect` and `GET /download/reflection-lab.zip`. Example request body for the reflection endpoint

```json
{
  "f": "1",
  "g": "x^2",
  "source": [-1, 1],
  "mirror": [-2, 2],
  "count": 121,
  "mode": "closest",
  "clamp": true,
  "adaptive": true,
  "mutual": false,
  "evolute_overlay": true
}
```

Count must be 11–1,001. Mode defaults to `closest` and also accepts `all` or `vertical`. Clamping defaults to true. The other flags default to false for API clients. Each direction contains rows `[Px, Py, Qx, Qy, Rx, Ry]` in `points`, aligned `clamped` and `tied` flags, and zero-based row indices in `paths`. Line gaps use JSON null. Calculations retain full precision. HTTP coordinates and the browser CSV use six significant digits. Invalid input returns HTTP 400 with `field` and `message`.

The third-party licences for Plotly.js (MIT), Inter and JetBrains Mono (SIL Open Font License) are in `static/vendor`.
