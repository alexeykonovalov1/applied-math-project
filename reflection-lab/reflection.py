"""Sample both directions with the same projection and branch rules."""

from math import atan2, dist, isfinite

import numpy as np

from expressions import InputError
from reflection_core import Curve, projector, reflection, tie_tolerance


def turning(a, b, c):
    u, v = b[4] - a[4], b[5] - a[5]
    x, y = c[4] - b[4], c[5] - b[5]
    return abs(atan2(u * y - v * x, u * x + v * y))


def match(left, right):
    """Pair adjacent samples by reciprocal nearest feet across local branches."""
    if not left or not right:
        return []
    if len(left) == len(right) == 1:
        return [(0, 0)]
    a = np.array([p[2:4] for p in left])
    b = np.array([p[2:4] for p in right])
    distance = np.hypot(a[:, None, 0] - b[:, 0], a[:, None, 1] - b[:, 1])
    prev = distance.argmin(axis=0)
    return [(i, int(j)) for i, j in enumerate(distance.argmin(axis=1)) if prev[j] == i]


def refine(samples, sample, budget):
    for _ in range(4):
        times = sorted(samples)
        edges = [match(samples[a], samples[b]) for a, b in zip(times, times[1:])]
        split = set()
        for i, (a, b, c) in enumerate(zip(times, times[1:], times[2:])):
            left, mid, right = samples[a], samples[b], samples[c]
            before = {j: k for k, j in edges[i]}
            if (
                len(left) != len(mid)
                or len(mid) != len(right)
                or any(
                    j in before and turning(left[before[j]], mid[j], right[k]) > 0.14
                    for j, k in edges[i + 1]
                )
            ):
                split.update(((a + b) / 2, (b + c) / 2))
        if not split or len(samples) >= budget:
            break
        sample(sorted(split)[: budget - len(samples)])


def branches(source, mirror, times, groups, mode):
    """Index paths separately so animation and CSV retain source order."""
    gaps = np.zeros(len(times) - 1, dtype=bool)
    if source.fn:
        t = np.array(times)
        gaps = source.breaks(t, source.fn(t))
    if mode == "vertical":
        t = np.array(times)
        gaps |= mirror.breaks(t, mirror.fn(t))
    paths, active = [], {}
    offset = 0
    for i, group in enumerate(groups):
        current = {}
        if i and not gaps[i - 1]:
            prior = groups[i - 1]
            for j, k in match(prior, group):
                a, b = prior[j], group[k]
                chord = dist(a[:2], b[:2])
                if mode != "vertical" and (
                    dist(a[2:4], b[2:4]) > 5 * chord or dist(a[4:], b[4:]) > 10 * chord
                ):
                    continue
                current[k] = active[j]
        for k in range(len(group)):
            if k not in current:
                current[k] = []
                paths.append(current[k])
            current[k].append(offset + k)
        active = current
        offset += len(group)
    return [path for path in paths if len(path) > 1]


def reflect(source, mirror, count, mode, clamp, adaptive):
    project = projector(source, mirror, mode, clamp)
    samples, flags = {}, {}

    def sample(times):
        for t, x, y in zip(times, *source.points_at(np.asarray(times))):
            x, y = float(x), float(y)
            feet = project(x, y) if isfinite(y) else []
            samples[t] = [reflection(x, y, q) for q in feet]
            flags[t] = [q.clamped for q in feet]

    sample(np.linspace(*source.span, count))
    if adaptive:
        refine(samples, sample, min(2001, count * 3))
    times = sorted(samples)
    groups = [samples[t] for t in times]
    points, clamped, tied = [], [], []
    ties = 0
    for t, rows in zip(times, groups):
        if not rows:
            continue
        distances = [dist(p[:2], p[2:4]) for p in rows]
        best = min(distances)
        nearest = [d - best <= tie_tolerance(best) for d in distances]
        multi = sum(nearest) > 1
        ties += multi
        points.extend(rows)
        clamped.extend(flags[t])
        tied.extend(multi and n for n in nearest)
    if not points:
        raise InputError(source.field, "No samples can be reflected. Check the sampling intervals.")
    return dict(
        points=points,
        skipped=sum(not g for g in groups),
        ties=ties,
        clamped=clamped,
        tied=tied,
        paths=branches(source, mirror, times, groups, mode),
    )


def evolute(curve):
    """Centres of curvature Q + (1+g'²)/g'' (-g',1), split at inflections."""
    if curve.fn is None:
        return []
    line = []
    previous = None
    for t, v in zip(*curve.points(801)):
        slope, second = curve.fn.derivatives(t)
        if isfinite(v) and isfinite(slope) and isfinite(second) and second:
            scale = (1 + slope * slope) / second
            x, y = t - scale * slope, v + scale
            if abs(x) <= 1e100 and abs(y) <= 1e100:
                if previous is not None and previous * second < 0:
                    line.append(None)
                line.append((float(x), float(y)))
                previous = second
                continue
        if previous is not None:
            line.append(None)
        previous = None
    return line


def compute(
    f,
    g,
    source,
    mirror,
    count,
    mutual=False,
    mode="closest",
    clamp=True,
    adaptive=False,
    evolute_overlay=False,
):
    for span, field in ((source, "source"), (mirror, "mirror")):
        if not (-1e6 <= span[0] < span[1] <= 1e6 and span[1] - span[0] >= 1e-6):
            raise InputError(
                field, "Use increasing limits between −10⁶ and 10⁶, at least 0.000001 apart."
            )
    if mode not in ("closest", "all", "vertical"):
        raise InputError("mode", "Choose closest, all or vertical reflection.")
    original, target = Curve(f, source, "f"), Curve(g, mirror, "g")
    f_line, f_gaps = original.line()
    g_line, g_gaps = target.line()
    options = count, mode, clamp, adaptive
    result = dict(
        original=f_line,
        mirror=g_line,
        forward=reflect(original, target, *options),
        reverse=reflect(target, original, *options) if mutual else None,
        vertical=target.vertical,
        gaps=f_gaps or g_gaps,
    )
    if evolute_overlay:
        with np.errstate(all="ignore"):
            result["evolute"] = evolute(target)
            if mutual:
                result["reverse_evolute"] = evolute(original)
    return result
