"""3-view visual hull.

Each silhouette is centred on its bounding-box centre and placed on the
appropriate world plane, then extruded perpendicular to that plane through
the combined bounding box. The boolean intersection of the three prisms is
the visual hull — a conservative envelope of the object.

Concavities not visible in any silhouette are not captured. For
fits-in-a-pocket use cases this is usually a feature, not a bug.
"""

from __future__ import annotations

from build123d import (
    Axis,
    Part,
    Plane,
    Polyline,
    extrude,
    make_face,
)

from .silhouette.base import Silhouette, View


def visual_hull(silhouettes: list[Silhouette], *, margin_mm: float = 2.0) -> Part:
    by_view = {s.view: s.centered() for s in silhouettes}
    missing = {View.TOP, View.FRONT, View.SIDE} - set(by_view)
    if missing:
        raise ValueError(f"Missing required views: {sorted(v.value for v in missing)}")

    top = by_view[View.TOP]
    front = by_view[View.FRONT]
    side = by_view[View.SIDE]

    x_extent = max(top.width, front.width)
    y_extent = max(top.height, side.width)
    z_extent = max(front.height, side.height)

    half_x = x_extent / 2 + margin_mm
    half_y = y_extent / 2 + margin_mm
    half_z = z_extent / 2 + margin_mm

    top_prism = _prism(top.polygon, Plane.XY, half_z)
    front_prism = _prism(front.polygon, Plane.XZ, half_y)
    side_prism = _prism(side.polygon, Plane.YZ, half_x)

    return top_prism & front_prism & side_prism


def _prism(polygon: tuple[tuple[float, float], ...], plane: Plane, half_depth: float) -> Part:
    face_xy = make_face(Polyline(*polygon, close=True))
    face = plane * face_xy
    return extrude(face, amount=half_depth, both=True)
