"""Closest-point reflections, adapted from alexeykonovalov1/applied-math-project.

The objective, bounded refinement, endpoint comparisons and distance/tie
tolerances follow test.py. The special projections follow the three demos.
"""
import math
import numpy as np
from scipy.optimize import minimize_scalar
from expressions import InputError, parse, VERTICAL

GRID_SIZE = 2001


class Curve:
    def __init__(self, expr, span, field):
        self.field = field
        self.span = span
        self.expr = expr.lower().strip().replace("−", "-")
        self.vertical = None
        if self.expr.startswith("x") and "=" in self.expr and field == "g":
            match = VERTICAL.fullmatch(self.expr)
            if not match or not abs(float(match[1])) <= 1e6:
                raise InputError("g", "Use x = number for a vertical line, or enter g(x) alone.")
            self.vertical = float(match[1])
            self.fn = None
        else:
            self.fn = parse(expr, field)

    def points(self, count):
        values = np.linspace(*self.span, count)
        if self.vertical is not None:
            return np.full_like(values, self.vertical), values
        return values, np.array([self.fn(t) for t in values])

    def line(self):
        """Put explicit gaps at invalid samples and sharp jumps across poles."""
        xs, ys = self.points(801 if self.fn else 2)
        if not np.any(np.isfinite(ys)):
            raise InputError(self.field, "No real values in this sampling interval. Check the domain.")
        line, gaps = [], False
        prev = None
        for x, y in zip(xs, ys):
            if not math.isfinite(y):
                if prev:
                    line.append(None)
                gaps, prev = True, None
                continue
            if self.fn and prev is not None:
                u, v = prev
                mid = self.fn((u+x)/2)
                # A continuous, locally linear segment has negligible midpoint error.
                delta = abs(y-v)
                discontinuous = not math.isfinite(mid)
                if not discontinuous and delta > 1e-6 and abs(mid - (y+v)/2) >= .4*delta:
                    # Distinguish a jump from a smooth extremum or a corner.
                    probes = [v] + [self.fn(u+(x-u)*i/8) for i in range(1, 8)] + [y]
                    jump = max(abs(b-a) for a, b in zip(probes, probes[1:]))
                    discontinuous = (not all(map(math.isfinite, probes)) or
                                     jump > .55*(max(probes)-min(probes)))
                if discontinuous:
                    line.append(None)
                    gaps = True
            prev = (float(x), float(y))
            line.append(prev)
        return line, gaps


def parabola_closest(a):
    # squared_mirror/squared.py, for P=(a,a), Q=(u,u²).
    roots = np.roots([2, 0, 1 - 2*a, -a])
    candidates = roots.real[np.abs(roots.imag) < 1e-9]
    d = (candidates-a)**2 + (candidates**2-a)**2
    u = float(candidates[np.argmin(d)])
    return u, u*u


def numerical_projection(mirror):
    grid, heights = mirror.points(GRID_SIZE)
    if not np.any(np.isfinite(heights)):
        raise InputError(mirror.field, "No finite mirror points. Try a different interval.")
    step = float(grid[1]-grid[0])
    refinements = 0

    def closest(x, y):
        nonlocal refinements
        if grid[0] <= x <= grid[-1] and mirror.fn(x) == y:
            return [(x, y)]

        def objective(t):
            h = mirror.fn(t)
            return (float(t)-x)**2 + (h-y)**2 if math.isfinite(h) else math.inf

        distances = (grid-x)**2 + (heights-y)**2
        distances[~np.isfinite(distances)] = np.inf
        padded = np.pad(distances, 1, constant_values=np.inf)
        indices = np.flatnonzero(np.isfinite(distances) &
                                 (distances <= padded[:-2]) & (distances <= padded[2:]))
        refinements += len(indices)
        if refinements > 15500:
            raise InputError(mirror.field, "Too many competing minima. Narrow the sampling interval or use fewer samples.")
        candidates = []
        for i in indices:
            bounds = (grid[max(0, i-1)], grid[min(len(grid)-1, i+1)])
            with np.errstate(invalid="ignore"):
                fit = minimize_scalar(objective, bounds=bounds, method="bounded",
                                      options={"xatol": step*1e-7})
            t = float(fit.x if fit.success and fit.fun < distances[i] else grid[i])
            candidates.append((t, objective(t)))
        best = min((distance for _, distance in candidates), default=math.inf)
        tolerance = max(1e-12, best*1e-9)
        kept = []
        for t, distance in sorted(candidates):
            if distance-best > tolerance or (kept and t-kept[-1][0] <= step*1e-4):
                continue
            kept.append((t, mirror.fn(t)))
        return kept
    return closest


def projector(source, mirror):
    if mirror.vertical is not None:
        return lambda x, y: [(mirror.vertical, y)]
    # The repo's direct projections are onto the whole line.
    if mirror.expr == "x":
        return lambda x, y: [((x+y)/2, (x+y)/2)]
    try:
        level = float(mirror.expr)
    except ValueError:
        level = None
    if level is not None and abs(level) <= 1e100:
        return lambda x, y: [(x, level)]
    if source.expr == "x" and mirror.expr in ("x^2", "x**2", "x²"):
        return lambda x, y: [parabola_closest(x)]
    return numerical_projection(mirror)


def reflect(source, mirror, count):
    project = projector(source, mirror)
    samples, skipped, ties = [], 0, 0
    for x, y in zip(*source.points(count)):
        if not math.isfinite(y):
            skipped += 1
            continue
        x, y = float(x), float(y)
        closest = project(x, y)
        if not closest:
            skipped += 1
        if len(closest) > 1:
            ties += 1
        for u, v in closest:
            samples.append((x, y, u, v, 2*u-x, 2*v-y))
    if not samples:
        raise InputError(source.field, "No samples can be reflected. Check the sampling intervals.")
    return dict(points=samples, skipped=skipped, ties=ties)


def compute(f, g, source, mirror, count, mutual=False):
    for span, field in ((source, "source"), (mirror, "mirror")):
        if not (-1e6 <= span[0] < span[1] <= 1e6 and span[1]-span[0] >= 1e-6):
            raise InputError(field, "Use increasing limits between −10⁶ and 10⁶, at least 0.000001 apart.")
    original, target = Curve(f, source, "f"), Curve(g, mirror, "g")
    f_line, f_gaps = original.line()
    g_line, g_gaps = target.line()
    forward = reflect(original, target, count)
    reverse = reflect(target, original, count) if mutual else None
    return dict(original=f_line, mirror=g_line, forward=forward, reverse=reverse,
                vertical=target.vertical, gaps=f_gaps or g_gaps)
