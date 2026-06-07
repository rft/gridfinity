"""Spec-compliant Gridfinity bin (via cqgridfinity) with a pocket cut
to match an arbitrary hull.

cqgridfinity builds the bin in cadquery; we wrap the underlying TopoDS
shape as a build123d Compound and subtract the (centred, optionally
inflated) hull from the top to form the pocket.

The bin is built with ``solid=True`` (fully filled block) so the pocket
shape is entirely under our control. Scoops and label flanges are
features of the default rectangular cavity and don't apply here.
"""

from __future__ import annotations

import math

from build123d import Compound, Part, Pos, offset
from cqgridfinity import GridfinityBox

GRID_UNIT_MM = 42.0
HEIGHT_UNIT_MM = 7.0
MIN_WALL_MM = 1.5
FLOOR_THICKNESS_MM = 2.0


def fit_units(
    hull: Part,
    *,
    clearance_mm: float,
    lip_inset_mm: float,
) -> tuple[int, int, int]:
    bb = hull.bounding_box()
    w = bb.size.X + 2 * (clearance_mm + MIN_WALL_MM)
    d = bb.size.Y + 2 * (clearance_mm + MIN_WALL_MM)
    h = bb.size.Z + clearance_mm + lip_inset_mm + FLOOR_THICKNESS_MM
    return (
        max(1, math.ceil(w / GRID_UNIT_MM)),
        max(1, math.ceil(d / GRID_UNIT_MM)),
        max(1, math.ceil(h / HEIGHT_UNIT_MM)),
    )


def make_bin(
    hull: Part,
    *,
    units: tuple[int, int, int] | None = None,
    clearance_mm: float = 1.0,
    lip_inset_mm: float = 1.0,
    magnet_holes: bool = False,
    no_lip: bool = False,
    unsupported_holes: bool = False,
) -> Compound:
    if units is None:
        units = fit_units(
            hull, clearance_mm=clearance_mm, lip_inset_mm=lip_inset_mm
        )
    wu, du, hu = units

    box = GridfinityBox(
        wu,
        du,
        hu,
        solid=True,
        holes=magnet_holes,
        scoops=False,
        labels=False,
        no_lip=no_lip,
        unsupported_holes=unsupported_holes,
    )
    bd_box = Compound(box.cq_obj.val().wrapped)

    inflated = offset(hull, amount=clearance_mm) if clearance_mm > 0 else hull
    bb = bd_box.bounding_box()
    hbb = inflated.bounding_box()

    dx = (bb.min.X + bb.max.X) / 2
    dy = (bb.min.Y + bb.max.Y) / 2
    dz = bb.max.Z - lip_inset_mm - hbb.max.Z
    pocket = Pos(dx, dy, dz) * inflated

    return bd_box - pocket
