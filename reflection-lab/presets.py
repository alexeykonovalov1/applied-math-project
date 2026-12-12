"""Equations, finite sampling intervals and view ranges from the Python demos."""
def preset(id, name, f, g, source, mirror, bounds, count=121):
    return dict(id=id, name=name, f=f, g=g, source=source, mirror=mirror,
                bounds=bounds, count=count)


PRESETS = [
    preset("line_across_parabola", "Line across parabola", "x", "x^2",
           [-2, 3], [-2.1, 2.1], [-2.4, 3.4, -2.4, 4.2], 151),
    preset("exponential", "Exponential across y-axis", "exp(x)", "x = 0",
           [-1.6, 1.6], [0, 5.2], [-1.85, 1.85, 0, 5.2]),
    preset("cubic_diagonal", "Cubic across diagonal", "0.25x^3 + 0.5", "x",
           [-2, 2], [-2.5, 2.5], [-2.75, 2.75, -2.75, 2.75]),
    preset("line_quartic", "Line across quartic", "0.22x + 1.8", "0.55(x^2 - 1)^2 - 0.5",
           [-1.35, 1.35], [-1.75, 1.75], None),
    preset("quadratic_cosine", "Quadratic across cosine", "0.10x^2 + 0.85", "0.55cos(3x)",
           [-1.8, 1.8], [-2.3, 2.3], None),
    preset("sine_horizontal", "Sine across horizontal", "0.9 + 0.45sin(2x)", "0.25",
           [-2, 2], [-2, 2], None),
]
