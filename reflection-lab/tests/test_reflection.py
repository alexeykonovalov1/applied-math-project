"""Numerical acceptance checks for Reflection Lab. Run from the project root."""

import io
import json
import math
import runpy
import sys
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import numpy as np
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import app
from expressions import InputError, parse
from presets import PRESETS
from reflection import compute
from reflection_core import Foot, minima, reflect_curve, select_feet


LAB = Path(__file__).resolve().parents[1]


def example(name, mutual=False):
    p = next(p for p in PRESETS if p["id"] == name)
    return compute(p["f"], p["g"], p["source"], p["mirror"], p["count"], mutual)


class ProjectTests(unittest.TestCase):
    def test_every_preset_both_directions_and_midpoint(self):
        for p in PRESETS:
            with self.subTest(preset=p["id"]):
                data = example(p["id"], True)
                self.assertFalse(data["gaps"])
                for direction in ("forward", "reverse"):
                    samples = np.array(data[direction]["points"])
                    self.assertGreaterEqual(len(samples), p["count"])
                    start, foot, final = np.split(samples, 3, axis=1)
                    np.testing.assert_allclose((start + final) / 2, foot, atol=1e-12)
                    np.testing.assert_allclose(start + 60 * (foot - start) / 30, final, atol=1e-12)

    def test_parabola_stationary_equation_and_fixed_points(self):
        x, y, u, v, r, s = np.array(example("line_across_parabola")["forward"]["points"]).T
        np.testing.assert_allclose(2 * u**3 + (1 - 2 * x) * u - x, 0, atol=1e-12)
        np.testing.assert_allclose(v, u * u)
        for a in (0, 1):
            idx = np.argmin(abs(x - a))
            np.testing.assert_allclose([r[idx], s[idx]], [a, a], atol=1e-12)

    def test_direct_projections(self):
        for name in ["sine_horizontal", "cubic_diagonal", "exponential"]:
            x, y, u, v, r, s = np.array(example(name)["forward"]["points"]).T
            expected = {
                "sine_horizontal": [x, 0.5 - y],
                "cubic_diagonal": [y, x],
                "exponential": [-x, np.exp(x)],
            }[name]
            np.testing.assert_allclose([r, s], expected, atol=1e-12)

    def test_quartic_keeps_both_closest_points(self):
        data = example("line_quartic")["forward"]
        self.assertEqual(data["ties"], 1)
        self.assertEqual(len(data["points"]), 122)
        a, b = [p for p in data["points"] if abs(p[0]) < 1e-12]
        self.assertLess(a[2], 0)
        self.assertAlmostEqual(a[2], -b[2], places=7)
        self.assertAlmostEqual(a[3], b[3], places=7)

    def test_numerical_competing_minima(self):
        img = compute("1+0.15sin(2x)", "x^2", [-2, 2], [-2, 2], 401)
        feet = [u for x, y, u, v, r, s in img["forward"]["points"] if x == 0]
        np.testing.assert_allclose(feet, [-math.sqrt(0.5), math.sqrt(0.5)], atol=1e-7)
        data = example("quadratic_cosine")
        for x, y, u, v, r, s in data["forward"]["points"]:
            self.assertAlmostEqual(v, 0.55 * math.cos(3 * u), places=12)
            self.assertAlmostEqual((u - x) + (v - y) * (-1.65 * math.sin(3 * u)), 0, places=5)

    def test_endpoint_and_corner(self):
        data = compute("0", "abs(x)", [-4, 4], [-1, 1], 21)
        self.assertEqual(data["forward"]["points"][0][2], -1)
        self.assertEqual(data["forward"]["points"][-1][2], 1)
        data = compute("-1", "abs(x)", [-1, 1], [-2, 2], 21)
        self.assertEqual(data["forward"]["points"][10][2:4], (0.0, 0.0))

    def test_undefined_samples_and_poles(self):
        data = compute("sqrt(x)", "x", [-1, 1], [-2, 2], 21)
        self.assertEqual(data["forward"]["skipped"], 10)
        self.assertTrue(data["gaps"])
        data = compute("1/(x-.3333)", "0", [-1, 1], [-1, 1], 21)
        self.assertIn(None, data["original"])
        with self.assertRaises(InputError):
            compute("x", "sqrt(-1)", [-1, 1], [-1, 1], 21)

    def test_vertical_reverse(self):
        data = compute("x", "x = 2", [-1, 1], [-1, 1], 21, True, clamp=False)
        self.assertEqual(data["vertical"], 2.0)
        for x, y, u, v, r, s in data["reverse"]["points"]:
            np.testing.assert_allclose([r, s], [y, 2], atol=1e-12)

    def test_math_syntax(self):
        for text, x, expected in [
            ("2(x+1)(x-1)", 3, 16),
            ("sin(pi/2)", 0, 1),
            ("-x^2", 2, -4),
            ("x³+x⁴", -2, 8),
            ("2e-1x", 5, 1),
            ("cos(2x)", 0, 1),
            ("x**2", 2, 4),
            ("ln(exp(x))", 1, 1),
        ]:
            self.assertAlmostEqual(parse(text, "f")(x), expected)

    def test_rejects_invalid_inputs(self):
        for text in (
            "",
            "sin(",
            "2//3",
            "x[0]",
            "1/",
            "y",
            "x.foo",
            "print(1)",
            "x,2",
            "2**",
            "x=4",
            "lambda x:x",
        ):
            with self.subTest(expr=text), self.assertRaises(InputError):
                parse(text, "f")
        for limits in ([1, 1], [5, -3], [-math.inf, 1]):
            with self.assertRaises(InputError):
                compute("x", "x^2", limits, [-2, 2], 121)


class GeometryTests(unittest.TestCase):
    def test_plateaus_and_constants(self):
        self.assertEqual(list(minima(np.array([1, 1, 4, 3, 3, 3, 4, 2]))), [(0, 1), (3, 5), (7, 7)])
        self.assertEqual(list(minima(np.ones(2001))), [(0, 2000)])
        for mirror in ["floor(x)", "ceil(x)", "1/4", "pi", "sin(pi/2)"]:
            with self.subTest(mirror=mirror):
                data = compute("x", mirror, [-2, 2], [-2, 2], 1001)
                self.assertEqual(data["forward"]["skipped"], 0)
        for expr in ("1/4", "pi", "cos(0)"):
            self.assertEqual(len(parse(expr, "g").polynomial), 1)
        self.assertEqual(
            compute("x", "1/4", [-2, 2], [-2, 2], 121), compute("x", "0.25", [-2, 2], [-2, 2], 121)
        )

    def test_analytic_line(self):
        for expr, m, b in [("1*x", 1, 0), ("2(x-1)/3", 2 / 3, -2 / 3), ("-3x+pi", -3, math.pi)]:
            rows = compute("cos(x)", expr, [-2, 2], [-10, 10], 151)["forward"]["points"]
            for x, y, u, v, r, s in rows:
                d = (y - m * x - b) / (1 + m * m)
                self.assertLess(math.dist((r, s), (x + 2 * m * d, y - 2 * d)), 1e-10)

    def test_geometry(self):
        for expr in ["2(x-.25)^2+1", "-x^2+x+2", "0.55cos(3x)", "sin(x)+0.2x^3", "exp(x)"]:
            g = parse(expr, "g")
            data = compute("1+0.2sin(3x)", expr, [-1.5, 1.5], [-3, 3], 101)["forward"]
            for row, clamped in zip(data["points"], data["clamped"]):
                x, y, u, v, r, s = row
                self.assertAlmostEqual(v, g(u), delta=1e-12)
                self.assertLess(abs(math.hypot(x - u, y - v) - math.hypot(r - u, s - v)), 1e-9)
                if not clamped:
                    self.assertLess(abs((x - u) + (y - v) * g.derivatives(u)[0]), 1e-11)

    def test_derivatives_and_vector_values(self):
        f = parse("sin(x^2)+exp(-x)/2", "g")
        xs = np.linspace(-2, 2, 31)
        np.testing.assert_allclose(f(xs), np.sin(xs**2) + np.exp(-xs) / 2)
        for x in xs:
            d, h = f.derivatives(x)
            self.assertAlmostEqual(d, 2 * x * math.cos(x * x) - math.exp(-x) / 2, places=12)
            self.assertAlmostEqual(
                h, 2 * math.cos(x * x) - 4 * x * x * math.sin(x * x) + math.exp(-x) / 2, places=12
            )
        self.assertTrue(math.isnan(parse("abs(x)", "g").derivatives(0)[0]))

    def test_intersections_preserved(self):
        for expr in ("x", "2x^2-3x+1", "cos(x)", "abs(x)", "floor(x)"):
            data = compute(expr, expr, [-2, 2], [-2, 2], 41)
            for row in data["forward"]["points"]:
                np.testing.assert_allclose(row[:2], row[4:], atol=1e-13, rtol=0)

    def test_swap_symmetry(self):
        for mode in ("closest", "all", "vertical"):
            opts = dict(
                mutual=True, mode=mode, count=41, adaptive=True, clamp=False, evolute_overlay=True
            )
            a = compute("cos(2x)", "x^2", [-1, 1], [-2, 2], **opts)
            b = compute("x^2", "cos(2x)", [-2, 2], [-1, 1], **opts)
            self.assertEqual(a["forward"], b["reverse"])
            self.assertEqual(a["reverse"], b["forward"])
            self.assertEqual(a["evolute"], b["reverse_evolute"])
            self.assertEqual(a["original"], b["mirror"])

    def test_boundary_consistency(self):
        for expr in ("x", "x+0*sin(x)", "1*x", "x^2", "x^2+0*sin(x)"):
            data = compute("0", expr, [-4, 4], [-1, 1], 21)["forward"]
            self.assertTrue(data["clamped"][0] and data["clamped"][-1])
            self.assertEqual((data["points"][0][2], data["points"][-1][2]), (-1, 1))
            free = compute("0", expr, [-4, 4], [-1, 1], 21, clamp=False)["forward"]
            self.assertFalse(any(free["clamped"]))
            self.assertGreater(free["points"][-1][2], 1)
        for expr in ("1/4", "x=0"):
            data = compute("x", expr, [-2, 2], [-1, 1], 21)["forward"]
            self.assertEqual(sum(data["clamped"]), 10)
            self.assertFalse(data["clamped"][5])
        bounded = compute("x", "x=2", [-1, 1], [-1, 1], 21, True)["reverse"]
        self.assertEqual(sum(bounded["clamped"]), 10)

    def test_euclidean_ties_and_deduplication(self):
        self.assertEqual(select_feet(0, 0, [Foot(0, 0), Foot(0, 5e-7)], False), [Foot(0, 0)])
        feet = [Foot(0, -1), Foot(1e-11, 1), Foot(1.1e-11, 1)]
        self.assertEqual(len(select_feet(0, 0, feet, False)), 2)

    def test_comparison_modes(self):
        args = ("1", "x^2", [-0.2, 0.2], [-2, 2], 11)
        result = compute(*args, mode="all", evolute_overlay=True)
        data = result["forward"]
        self.assertEqual(len(data["points"]), 22)
        self.assertEqual(sum(data["tied"]), 2)
        self.assertEqual(len(data["paths"]), 2)
        self.assertEqual(result["evolute"][400], (0, 0.5))
        for x, y, u, v, r, s in compute(*args, mode="vertical")["forward"]["points"]:
            self.assertEqual(x, r)
            self.assertAlmostEqual(s, 2 * x * x - y)
        with self.assertRaises(InputError):
            compute("x", "x=0", [-1, 1], [-1, 1], 11, mode="vertical")

    def test_branch_breaks_and_refinement_budget(self):
        for expr, mirror, mode in [
            ("1/(x-.123)", "0", "closest"),
            ("0", "tan(x)", "vertical"),
            ("1", "x^2", "closest"),
        ]:
            data = compute(expr, mirror, [-2, 2], [-2, 2], 81, mode=mode)["forward"]
            self.assertGreaterEqual(len(data["paths"]), 2)
            for path in data["paths"]:
                for a, b in zip(path, path[1:]):
                    p, q = data["points"][a], data["points"][b]
                    if mode == "vertical":
                        self.assertEqual(
                            math.floor((p[0] + math.pi / 2) / math.pi),
                            math.floor((q[0] + math.pi / 2) / math.pi),
                        )
                    elif mirror == "0":
                        self.assertEqual(p[0] < 0.123, q[0] < 0.123)
                    else:
                        self.assertEqual(p[2] < 0, q[2] < 0)
        data = compute("abs(x)", "0", [-1, 1], [-1, 1], 21, adaptive=True)
        self.assertGreater(len(data["forward"]["points"]), 21)
        self.assertLessEqual(len(data["forward"]["points"]), 63)


class EndpointTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.params = dict(f="x", g="x^2", source=[-2, 2], mirror=[-2, 2], count=41, mutual=True)

    def post(self, **changes):
        response = self.client.post("/api/reflect", json=self.params | changes)
        json.loads(response.content, parse_constant=lambda value: self.fail(value))
        return response

    def test_singularities(self):
        for expr in ["1/x", "sqrt(x)", "log(x)", "tan(x)", "abs(x)", "x^.5", "floor(x)", "1/4"]:
            with self.subTest(expr=expr):
                response = self.post(g=expr, evolute_overlay=True, adaptive=True)
                self.assertEqual(response.status_code, 200, response.text[:100])
                body = response.json()
                if expr in ("1/x", "log(x)", "tan(x)"):
                    self.assertIn(None, body["mirror"])
                for name in ("forward", "reverse"):
                    d = body[name]
                    self.assertEqual(len(d["points"]), len(d["clamped"]))
                    self.assertEqual(len(d["points"]), len(d["tied"]))

    def test_invalid_requests(self):
        for bad in [
            "9**9**9",
            "x^(9^9)",
            "1e999",
            "sqrt(-1)",
            "1/0",
            '__import__("os")',
            "x.__class__",
            "x//3",
            "sin(",
            "+" * 130 + "x",
            "a" * 161,
        ]:
            with self.subTest(expr=bad):
                response = self.post(g=bad)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json()["field"], "g")
        self.assertEqual(self.post(mode="invalid").status_code, 400)
        self.assertEqual(self.post(count=1002).status_code, 400)
        self.assertEqual(self.post(f="1e80", clamp=False, mutual=False).status_code, 200)

    def test_source_download(self):
        response = self.client.get("/download/reflection-lab.zip")
        self.assertEqual(response.status_code, 200)
        with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
            self.assertIsNone(archive.testzip())
            for name in [
                "reflection_core.py",
                "app.py",
                "static/app.js",
                "tests/test_reflection.py",
            ]:
                self.assertEqual(archive.read("reflection-lab/" + name), (LAB / name).read_bytes())
            self.assertFalse(
                any("__pycache__" in name or ".." in name for name in archive.namelist())
            )
        self.assertEqual(self.client.get("/static/vendor/plotly.min.js").status_code, 200)


@unittest.skipUnless((LAB.parent / "reflection_variations.py").exists(), "standalone checkout only")
class DemoTests(unittest.TestCase):
    def test_callable_compatibility(self):
        rows = reflect_curve(lambda x: 1, lambda x: x * x, source_samples=21)
        self.assertEqual(len(rows), 22)
        for p, q, r in rows:
            self.assertAlmostEqual(math.dist(p, q), math.dist(q, r), places=12)

    def test_scripts_use_shared_solver(self):
        for script in (
            "test.py",
            "reflection_variations.py",
            "linear_mirror/exponential.py",
            "squared_mirror/squared.py",
        ):
            with self.subTest(script=script), patch.object(sys, "path", sys.path.copy()):
                demo = runpy.run_path(str(LAB.parent / script))
                self.assertIs(demo["reflect_curve"], reflect_curve)
                if script == "test.py":
                    rows = reflect_curve(demo["f"], demo["m"], source_samples=21)
                    self.assertEqual(len(rows), 22)
                else:
                    self.assertIs(demo["PRESETS"], PRESETS)

    def test_demos_agree_with_lab(self):
        for p in PRESETS:
            images = reflect_curve(
                p["f"], p["g"], p["source"], mirror_range=p["mirror"], source_samples=p["count"]
            )
            np.testing.assert_allclose(
                [a + b + c for a, b, c in images], example(p["id"])["forward"]["points"], atol=1e-12
            )


if __name__ == "__main__":
    unittest.main()
