"""Shared curve sampling, constrained projection and reflection geometry."""

from math import hypot, inf, isfinite, nan, sqrt
from typing import NamedTuple

import numpy as np
from scipy.optimize import brentq, minimize_scalar

from expressions import VERTICAL, InputError, parse

GRID_SIZE = 2001
MAX_REFINEMENTS = 15500


def evaluate(function, x):
    try:
        y = float(function(float(x)))
        return y if abs(y) <= 1e100 else nan
    except (ArithmeticError, ValueError, TypeError):
        return nan


class CallableGraph:
    """Adapter for the original Python demos' scalar callable API."""

    polynomial = None

    def __init__(self, fn):
        self.fn = fn

    def __call__(self, t):
        if np.isscalar(t):
            return evaluate(self.fn, t)
        return np.vectorize(self, otypes=[float])(t)

    def derivatives(self, t):
        h = 6e-6 * max(1.0, abs(t))
        return (self(t + h) - self(t - h)) / (2 * h), nan


class Curve:
    def __init__(self, expr, span, field):
        self.field = field
        self.span = tuple(span)
        self.vertical = None
        if callable(expr):
            self.fn = CallableGraph(expr)
        elif "=" in expr:
            match = VERTICAL.fullmatch(expr.lower().strip().replace("−", "-"))
            if not match or not abs(float(match[1])) <= 1e6:
                raise InputError(
                    field, "Use x = number for a vertical line, or enter a function of x."
                )
            self.vertical = float(match[1])
            self.fn = None
        else:
            self.fn = parse(expr, field)

    def points_at(self, t):
        if self.vertical is not None:
            return np.full_like(t, self.vertical), t
        return t, self.fn(t)

    def points(self, count):
        return self.points_at(np.linspace(*self.span, count))

    def grid(self, count, span=None):
        """Preserve the base grid and refine steep or turning chords in batches."""
        t = np.linspace(*self.span, count)
        if span is not None:
            # Geometric spacing keeps the original resolution near both edges.
            for edge, limit in zip(self.span, span):
                length = abs(limit - edge)
                if length > 0:
                    step = min(length, (self.span[1] - self.span[0]) / (count - 1))
                    extra = np.geomspace(step, length, 513)
                    t = np.union1d(t, edge + np.sign(limit - edge) * extra)
        limit = len(t) + count
        for _ in range(4):
            y = self.fn(t)
            mid = t[:-1] + np.diff(t) / 2
            m = self.fn(mid)
            with np.errstate(all="ignore"):
                turn = abs(
                    np.arctan2(m - y[:-1], mid - t[:-1]) - np.arctan2(y[1:] - m, t[1:] - mid)
                )
                error = abs(m - (y[1:] + y[:-1]) / 2)
                score = np.maximum(
                    turn / 0.06, error / (0.01 * np.diff(t) + 0.01 * abs(np.diff(y)))
                )
            score[np.isfinite(m) != (np.isfinite(y[1:]) & np.isfinite(y[:-1]))] = inf
            ids = np.flatnonzero(score > 1)
            if not len(ids) or len(t) >= limit:
                break
            ids = ids[np.argsort(-score[ids])[: limit - len(t)]]
            t = np.union1d(t, mid[ids])
        return t, self.fn(t)

    def breaks(self, t, y):
        """Detect jumps between valid endpoints, including off-grid poles."""
        mid = self.fn(t[:-1] + np.diff(t) / 2)
        delta = abs(np.diff(y))
        gaps = ~np.isfinite(mid) | ~np.isfinite(y[:-1]) | ~np.isfinite(y[1:])
        ids = np.flatnonzero(
            ~gaps & (delta > 1e-10) & (abs(mid - (y[1:] + y[:-1]) / 2) >= 0.4 * delta)
        )
        if len(ids):
            probes = self.fn(np.linspace(t[ids], t[ids + 1], 9))
            gaps[ids] = ~np.isfinite(probes).all(axis=0) | (
                np.max(abs(np.diff(probes, axis=0)), axis=0) > 0.55 * np.ptp(probes, axis=0)
            )
        return gaps

    def line(self):
        if self.vertical is not None:
            return list(zip(*self.points(2))), False
        t, y = self.grid(801)
        if not np.any(np.isfinite(y)):
            raise InputError(
                self.field, "No real values in this sampling interval. Check the domain."
            )
        gaps = self.breaks(t, y)
        line = [] if isfinite(y[0]) else [None]
        for i, (x, v) in enumerate(zip(t, y)):
            if i and gaps[i - 1] and line and line[-1] is not None:
                line.append(None)
            if isfinite(v):
                line.append((float(x), float(v)))
        return line, bool(gaps.any())


def minima(d):
    """One seed per strict local minimum, including flat runs at either edge."""
    starts = np.r_[0, np.flatnonzero(d[1:] != d[:-1]) + 1]
    ends = np.r_[starts[1:] - 1, len(d) - 1]
    values = d[starts]
    mask = (values < np.r_[inf, values[:-1]]) & (values < np.r_[values[1:], inf])
    return zip(starts[mask], ends[mask])


class Foot(NamedTuple):
    u: float
    v: float
    clamped: bool = False


def tie_tolerance(distance):
    return max(1e-9, distance * 1e-6)


def select_feet(x, y, feet, all_minima):
    candidates = sorted(
        (hypot(q.u - x, q.v - y), q) for q in feet if isfinite(q.u) and isfinite(q.v)
    )
    if not candidates:
        return []
    best = candidates[0][0]
    kept = []
    for d, q in candidates:
        if not all_minima and d - best > tie_tolerance(best):
            break
        if all(hypot(q.u - p.u, q.v - p.v) > 1e-9 for p in kept):
            kept.append(q)
    return sorted(kept)


def search_span(source, mirror):
    """Pad by the distance to a known mirror point for each source sample."""
    x, y = source.points(257)
    valid = np.isfinite(y)
    x, y = x[valid], y[valid]
    a, b = mirror.span
    if not len(x):
        return a, b
    d = abs(y - mirror.fn(x))
    if not np.isfinite(d).all():
        t, v = mirror.points(257)
        finite = np.flatnonzero(np.isfinite(v))
        if len(finite):
            i = finite[len(finite) // 2]
            d = np.where(np.isfinite(d), d, np.hypot(x - t[i], y - v[i]))
    pad = min(1e8, max(d, default=0.0))
    return min(a, min(x)) - pad, max(b, max(x)) + pad


def line_foot(x, y, slope, offset, span):
    raw = (x + slope * (y - offset)) / (1 + slope * slope)
    u = min(max(raw, span[0]), span[1])
    return Foot(u, slope * u + offset, abs(u - raw) * (1 + slope * slope) > 1e-10)


def quadratic_feet(x, y, a, b, c, span):
    # Half the derivative of squared distance is a cubic. Its increasing
    # intervals contain precisely the negative-to-positive crossings.
    def F(t):
        return (t - x) + ((a * t + b) * t + c - y) * (2 * a * t + b)

    lo, hi = span
    if not isfinite(lo):
        # No closest point can be farther horizontally than the distance to
        # (x,g(x)). Include both turning points for the all-minima mode.
        radius = max(1.0, abs((a * x + b) * x + c - y), abs(b / a), sqrt(abs((c - y) / a)))
        if not isfinite(radius):
            raise InputError("mirror", "Reduce the coefficient range of the quadratic.")
        lo, hi = x - 4 * radius, x + 4 * radius

    def point(t, clamped=False):
        return Foot(t, (a * t + b) * t + c, clamped)

    if F(lo) > 0:
        yield point(lo, F(lo) > 1e-10)
    if F(hi) < 0:
        yield point(hi, F(hi) < -1e-10)
    # F'(t) = 6a²(t+b/2a)² + 1 + 2a(c-y) - b²/2.
    disc = b * b / 2 - 1 - 2 * a * (c - y)
    intervals = [(lo, hi)]
    if disc > 0:
        center, delta = -b / (2 * a), sqrt(disc / 6) / abs(a)
        intervals = [(lo, min(hi, center - delta)), (max(lo, center + delta), hi)]
    for left, right in intervals:
        if left < right and F(left) <= 0 <= F(right):
            if (F(left) == 0 and left != lo) or (F(right) == 0 and right != hi):
                continue  # double root, no change of sign
            try:
                yield point(brentq(F, left, right, xtol=1e-14, rtol=1e-15, maxiter=1200))
            except (RuntimeError, ValueError) as exc:
                raise InputError(
                    "mirror", "Reduce the coefficient range of the quadratic."
                ) from exc


def numerical_projection(mirror, span, grid_size, all_minima):
    fn = mirror.fn
    t, g = mirror.grid(grid_size, span)
    if not np.isfinite(g).any():
        raise InputError(mirror.field, "No finite mirror points. Try a different interval.")
    refinements = 0

    def closest(x, y):
        nonlocal refinements

        def distance(u):
            v = fn(u)
            return hypot(u - x, v - y) if isfinite(v) else inf

        def F(u):
            slope, _ = fn.derivatives(u)
            if not isfinite(slope):
                h = 6e-6 * max(1.0, abs(u))
                slope = (fn(u + h) - fn(u - h)) / (2 * h)
            return (u - x) + (fn(u) - y) * slope

        d = np.hypot(t - x, g - y)
        d[~np.isfinite(d)] = inf
        seeds = list(minima(d))
        # No point in a bracket outside the best known distance can win.
        # Discard those brackets before charging the refinement budget.
        if not all_minima:
            bound = float(d.min())
            reach = bound + tie_tolerance(bound)
            seeds = [
                (i, j)
                for i, j in seeds
                if t[max(0, i - 1)] <= x + reach and t[min(len(t) - 1, j + 1)] >= x - reach
            ]
        refinements += len(seeds)
        if refinements > MAX_REFINEMENTS:
            raise InputError(
                mirror.field,
                "Too many competing minima. Narrow the sampling interval or use fewer samples.",
            )
        feet = []
        for left, right in seeds:
            lo, hi = float(t[max(0, left - 1)]), float(t[min(len(t) - 1, right + 1)])
            u = float(t[(left + right) // 2])
            fl, fh = F(lo), F(hi)
            root = None
            if fl <= 0 <= fh:
                try:
                    r = brentq(F, lo, hi, xtol=1e-14, rtol=1e-15)
                    # A small parameter error can produce a large residual on
                    # steep graphs. Scale the root check by the derivative of F.
                    slope, second = fn.derivatives(r)
                    curvature = 1 + slope * slope + (fn(r) - y) * second
                    tolerance = max(1e-10, abs(curvature) * 1e-13) if isfinite(curvature) else 1e-10
                    if distance(r) <= distance(u) + 1e-13 and abs(F(r)) <= tolerance:
                        root = r
                except (ValueError, RuntimeError):
                    pass  # singular or discontinuous bracket
            if root is not None:
                u = root
            elif not ((u == t[0] and fl > 0) or (u == t[-1] and fh < 0)):
                # Corners and steps need direct minimization. Keep exact
                # grid points (notably zero) when they are just as good.
                with np.errstate(all="ignore"):
                    fit = minimize_scalar(
                        distance, bounds=(lo, hi), method="bounded", options={"xatol": 1e-14}
                    )
                if fit.success and fit.fun < distance(u):
                    u = float(fit.x)
            clamped = (u == t[0] and fl > 1e-10) or (u == t[-1] and fh < -1e-10)
            feet.append(Foot(u, fn(u), bool(clamped)))
        return feet

    return closest


def projector(source, mirror, mode="closest", clamp=True, grid_size=GRID_SIZE):
    interval = mirror.span if clamp else (-inf, inf)
    all_minima = mode == "all"
    if mode == "vertical":
        if mirror.vertical is not None or source.vertical is not None:
            raise InputError(
                source.field if source.vertical is not None else mirror.field,
                "Vertical algebraic reflection needs two functions of x.",
            )

        def vertical(x, y):
            v = mirror.fn(x)
            return [Foot(x, v)] if interval[0] <= x <= interval[1] and isfinite(v) else []

        return vertical
    if mirror.vertical is not None:

        def vertical_line(x, y):
            v = min(max(y, interval[0]), interval[1])
            return [Foot(mirror.vertical, v, abs(y - v) > 1e-10)]

        return vertical_line
    poly = mirror.fn.polynomial
    if poly is not None and len(poly) < 3:
        slope = float(poly[1]) if len(poly) > 1 else 0.0
        return lambda x, y: [line_foot(x, y, slope, float(poly[0]), interval)]
    if poly is not None:
        c, b, a = map(float, poly)

        def candidates(x, y):
            return quadratic_feet(x, y, a, b, c, interval)
    else:
        candidates = numerical_projection(
            mirror, None if clamp else search_span(source, mirror), grid_size, all_minima
        )

    def project(x, y):
        fixed = interval[0] <= x <= interval[1] and mirror.fn(x) == y
        if fixed and not all_minima:
            return [Foot(x, y)]
        feet = list(candidates(x, y))
        if fixed:
            feet.append(Foot(x, y))
        return select_feet(x, y, feet, all_minima)

    return project


def reflection(x, y, foot):
    u, v, _ = foot
    return x, y, u, v, 2 * u - x, 2 * v - y


class Reflection(NamedTuple):
    source: tuple[float, float]
    mirror: tuple[float, float]
    reflected: tuple[float, float]


def reflect_curve(
    source,
    mirror,
    x_range=(-2.0, 2.0),
    *,
    mirror_range=None,
    source_samples=401,
    mirror_samples=GRID_SIZE,
):
    """Keep the standalone demos' callable interface, also accepting expressions."""
    if mirror_range is None:
        mirror_range = x_range
    if any(not (isfinite(lo) and isfinite(hi) and lo < hi) for lo, hi in (x_range, mirror_range)):
        raise ValueError("Each interval must have finite, increasing endpoints.")
    if source_samples < 2 or mirror_samples < 3:
        raise ValueError("Use at least 2 source samples and 3 mirror samples.")
    original, target = Curve(source, x_range, "f"), Curve(mirror, mirror_range, "g")
    project = projector(original, target, grid_size=mirror_samples)
    images = []
    for x, y in zip(*original.points(source_samples)):
        if isfinite(y):
            for q in project(float(x), float(y)):
                row = reflection(float(x), float(y), q)
                images.append(Reflection(row[:2], row[2:4], row[4:]))
    return images
