"""Write IronLab figures as .fig.json (schema 0.10, read by IronLab 0.18).

IronLab has no Python API yet, so this writes its JSON encoding directly. It covers what the
site needs, a grid of 2-D axes holding series: https://ironlab.org/reference/figure-schema/
"""

import itertools
import json
import math
from pathlib import Path


def _text(content: str | None, latex: bool = True) -> dict | None:
    return None if content is None else {"content": content, "interpreter": "latex" if latex else "none"}


def _axis(label: str | None) -> dict:
    return {"label": _text(label), "scale": "linear", "limits": {"type": "auto"}, "reverse": False,
            "ticks": {"type": "auto"}, "tick_labels": {"type": "auto"}, "grid": True}


class Figure:
    def __init__(self, rows: int = 1, cols: int = 1, width_mm: float = 160, height_mm: float = 100):
        self._ids = itertools.count()
        self.spec = {
            "schema_version": "0.10.0",
            "id": next(self._ids),
            "title": None,
            "size": {"width_mm": width_mm, "height_mm": height_mm},
            "font_set": "stix_two",
            "font_size_pt": 9.0,
            "background": "#ffffff",
            "layout": {"rows": rows, "cols": cols},
            "data": [],
            "axes": [],
            "links": [],
            "provenance": {"ironlab_version": "0.18.0", "typesetter": "latex-rust",
                           "typesetter_version": "2.1.1", "fonts": ["STIX Two Text", "STIX Two Math"]},
        }

    def axes(self, row: int, col: int, title=None, xlabel=None, ylabel=None, legend=None) -> "Axes":
        """2-D axes in a tile. legend is a location such as "best", or None for no legend."""
        spec = {
            "id": next(self._ids),
            "cell": {"row": row, "col": col, "row_span": 1, "col_span": 1},
            "projection": {"type": "two_d"},
            "title": _text(title),
            "title_align": "center",
            "x": _axis(xlabel), "y": _axis(ylabel), "z": _axis(None),
            "aspect": {"type": "auto"},
            "aspect_adjust": "box",
            "box": True,
            "legend": legend and {"type": "inside", "value": {
                "location": legend, "boxed": True,
                "layout": {"columns": {"type": "count", "value": 1}, "order": "column_major"}}},
            "artists": [],
        }
        self.spec["axes"].append(spec)
        return Axes(self, spec)

    def data(self, values) -> int:
        """Store a 1-D array and return its id. NaN and infinities are written as gaps."""
        values = [float(v) if math.isfinite(v) else None for v in values]
        self.spec["data"].append({"id": (i := next(self._ids)), "name": None,
                                  "array": {"shape": [len(values)], "values": values}})
        return i

    def save(self, path: Path) -> None:
        path.write_text(json.dumps(self.spec, separators=(",", ":")))


class Axes:
    def __init__(self, figure: Figure, spec: dict):
        self.figure, self.spec = figure, spec

    def series(self, x, y, label=None, color="#000000", width=0.75, dash="solid", marker="none"):
        """A line (dash "solid", "dotted", ...), markers ("circle", ...), or both."""
        colour = {"type": "rgba", "color": color}
        self.spec["artists"].append({
            "type": "series",
            "id": next(self.figure._ids),
            "label": _text(label, latex=False),
            "visible": True,
            "x": self.figure.data(x), "y": self.figure.data(y), "z": None,
            "line": {"color": colour, "width_pt": width, "dash": dash},
            "marker": {"shape": marker, "size_pt": 3.0, "face": colour, "edge": colour},
            "size_data": None, "color_data": None, "color_scale": None,
            "x_coords": "data", "y_coords": "data", "clip": True,
        })
