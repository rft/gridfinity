"""Pluggable silhouette extraction.

A ``SilhouetteExtractor`` turns one photograph plus the calibration-square
side length into a 2D polygon in millimetres. Swap implementations to use
classical CV, a foundation model, hand-traced SVG, etc.

Coordinate convention for returned polygons (looking at the photo as-is):
- Origin at the centre of the calibration square.
- +x to the right, +y up.

The three views fed to the hull builder must be taken consistently:
- ``TOP``  : camera looks down. Image right = world +X, image up = world +Y.
- ``FRONT``: camera looks at object's front. Image right = world +X, up = +Z.
- ``SIDE`` : camera looks at object's right side. Image right = world +Y, up = +Z.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Protocol, runtime_checkable

Point2D = tuple[float, float]


class View(str, Enum):
    TOP = "top"
    FRONT = "front"
    SIDE = "side"


@dataclass(frozen=True)
class Silhouette:
    """Closed 2D polygon in millimetres."""

    polygon: tuple[Point2D, ...]
    view: View

    @property
    def bounds(self) -> tuple[float, float, float, float]:
        xs = [p[0] for p in self.polygon]
        ys = [p[1] for p in self.polygon]
        return (min(xs), min(ys), max(xs), max(ys))

    @property
    def width(self) -> float:
        x0, _, x1, _ = self.bounds
        return x1 - x0

    @property
    def height(self) -> float:
        _, y0, _, y1 = self.bounds
        return y1 - y0

    def centered(self) -> "Silhouette":
        x0, y0, x1, y1 = self.bounds
        cx = (x0 + x1) / 2
        cy = (y0 + y1) / 2
        return Silhouette(
            polygon=tuple((x - cx, y - cy) for x, y in self.polygon),
            view=self.view,
        )


@runtime_checkable
class SilhouetteExtractor(Protocol):
    """Anything that maps (image, view, square_size_mm) → metric polygon."""

    def extract(
        self,
        image_path: Path,
        view: View,
        *,
        square_size_mm: float,
    ) -> Silhouette: ...
