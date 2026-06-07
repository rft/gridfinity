# Model Generator

Turn three photographs of an object into a Gridfinity bin sized to hold it.

The pipeline is:

```
3 photos (top / front / side, each with a calibration square)
        │
        ▼  SilhouetteExtractor  (swappable: OpenCV, AI model, hand-traced SVG…)
3 metric 2D polygons
        │
        ▼  visual_hull          (build123d)
3D solid (visual hull)
        │
        ▼  make_bin             (spec-compliant Gridfinity bin via cqgridfinity,
                                  with custom pocket cut to match the hull)
final Part (+ STL export)
```

---

## 1. Print the calibration square

```bash
uv run python src/calibration_square.py
```

This produces `models/calibration_square.stl` — a 50 × 50 × 1 mm flat tile.
Print it (any colour, but pure white on a dark surface is easiest for the
classical detector).

If you change the size, pass the new edge length as `square_size_mm` when
you call `generate_bin`.

---

## 2. Take the three photos

You need exactly three views: **top**, **front**, **side**. For each one:

- Lay the calibration square flat in the same plane you want to silhouette
  (next to the object, not behind or under it).
- Use a contrasting background. A dark cloth / sheet of paper makes both
  the white square and the object easy to segment.
- The whole square must be visible and unobstructed.
- Phone perspective is fine — the homography step rectifies the plane.
- Avoid harsh shadows that the threshold could mistake for object pixels.

### View conventions

The hull builder maps each photo's 2D axes to world axes. Take the photos
so this is consistent:

| View    | Camera looks toward | Image right →  | Image up → |
|---------|---------------------|----------------|------------|
| `TOP`   | −Z (straight down)  | world +X       | world +Y   |
| `FRONT` | −Y                  | world +X       | world +Z   |
| `SIDE`  | −X (from the right) | world +Y       | world +Z   |

In practice this means: pick a "front" of the object, stick to it. The
**top** photo's "up" direction in the frame should match the **side**
photo's "into the page" direction (both = world +Y).

If the bin comes out rotated or stretched along the wrong axis, the
likely cause is that one of the views was taken from the wrong angle.

Save the photos as e.g.:

```
photos/top.jpg
photos/front.jpg
photos/side.jpg
```

---

## 3. Generate the bin

Default run (expects photos in `photos/`):

```bash
uv run python -m model_generator.main
```

Output:

- The bin appears in the OCP CAD Viewer panel (via `show()`).
- An STL is written to `models/generated_bin.stl`.

### From your own script

```python
from pathlib import Path
from model_generator.main import generate_bin

result = generate_bin(
    top_image=Path("photos/top.jpg"),
    front_image=Path("photos/front.jpg"),
    side_image=Path("photos/side.jpg"),
    square_size_mm=50.0,   # edge length of the calibration square
    clearance_mm=1.0,      # how much oversized the pocket is per side
    lip_inset_mm=1.0,      # how far below the bin's top face the pocket starts
)

result.hull   # the visual hull Part
result.bin    # the bin with pocket cut, ready to export
```

To force a specific grid size instead of auto-sizing:

```python
result = generate_bin(..., units=(2, 1, 3))   # 2×1 footprint, 3 height units
```

---

## 4. Swapping the silhouette extractor

The extraction step is a `Protocol`, so any object with a matching
`extract(...)` method works. From `src/model_generator/silhouette/base.py`:

```python
@runtime_checkable
class SilhouetteExtractor(Protocol):
    def extract(
        self,
        image_path: Path,
        view: View,
        *,
        square_size_mm: float,
    ) -> Silhouette: ...
```

### Example: an AI-backed extractor

```python
from pathlib import Path
from model_generator.silhouette import Silhouette, View
from model_generator.main import generate_bin


class SAMExtractor:
    """Hypothetical: use a segmentation model for the mask, then classical
    homography (or pre-rectified images) for the metric scale."""

    def __init__(self, model):
        self.model = model

    def extract(self, image_path: Path, view: View, *, square_size_mm: float) -> Silhouette:
        mask = self.model.segment(image_path)         # → binary mask
        polygon_mm = mask_to_metric_polygon(           # your scale logic
            mask, square_size_mm=square_size_mm,
        )
        return Silhouette(polygon=polygon_mm, view=view)


result = generate_bin(
    top_image=Path("photos/top.jpg"),
    front_image=Path("photos/front.jpg"),
    side_image=Path("photos/side.jpg"),
    extractor=SAMExtractor(my_model),
)
```

What the extractor is responsible for:

1. **Finding the object outline** (mask, contour, vector path — whatever).
2. **Resolving the metric scale** (most commonly via the calibration
   square; an AI extractor could also accept a known px/mm if photos
   are pre-rectified).
3. **Returning** a `Silhouette` whose polygon coordinates are in
   millimetres, with origin at the calibration square's centre, +x
   right, +y up.

---

## 5. Tuning the OpenCV extractor

The defaults are in `OpenCVExtractor`'s dataclass fields:

| Field                     | Default | Meaning |
|---------------------------|---------|---------|
| `px_per_mm`               | 10.0    | Resolution of the rectified canvas. Higher = more detail, slower. |
| `contour_epsilon_mm`      | 0.3     | Polygon simplification tolerance. Lower = more vertices, finer outline. |
| `square_mask_padding_mm`  | 2.0     | Extra padding around the calibration square when masking it out. |
| `use_convex_hull`         | False   | If True, replaces the contour with its convex hull (most conservative pocket). |
| `object_inverted`         | True    | True = object is darker than background after rectification. Flip for dark-on-light scenes. |

Pass a configured instance:

```python
from model_generator.silhouette import OpenCVExtractor
from model_generator.main import generate_bin

ext = OpenCVExtractor(px_per_mm=20.0, contour_epsilon_mm=0.1, use_convex_hull=True)
result = generate_bin(..., extractor=ext)
```

---

## 6. Tuning the bin

The bin body is generated by [`cqgridfinity`](https://github.com/michaelgale/cq-gridfinity)
as a fully-solid Gridfinity block (so the exterior — base profile,
stacking lip, magnet holes — is spec-compliant and will mate with
standard baseplates and stack with other Gridfinity bins). We then cut
the pocket ourselves from the top, so the pocket shape matches the hull
exactly.

`make_bin` accepts:

| Argument             | Default | Meaning |
|----------------------|---------|---------|
| `units`              | auto    | `(w, d, h)` in grid units. Omit to auto-fit from the hull. |
| `clearance_mm`       | 1.0     | Pocket grows by this much in every direction. 0.5 = snug, 1.5+ = loose. |
| `lip_inset_mm`       | 1.0     | Distance from the bin's top face down to the top of the pocket (gives a rim). |
| `magnet_holes`       | False   | Add magnet/screw holes to the base. |
| `unsupported_holes`  | False   | Use the 3D-printer-friendly hole profile (use with `magnet_holes=True`). |
| `no_lip`             | False   | Remove the top stacking lip. |

Constants near the top of `bin.py` (`MIN_WALL_MM`, `FLOOR_THICKNESS_MM`)
control how much breathing room `fit_units` reserves around the pocket.
Grid dimensions (`GRID_UNIT_MM = 42`, `HEIGHT_UNIT_MM = 7`) are the
Gridfinity standard and shouldn't normally be changed.

### Other cqgridfinity options

`scoops` and `labels` are features of cqgridfinity's default rectangular
cavity and don't apply when we cut our own pocket. To use them you'd need
to switch to `solid=False` and accept the default cavity shape — see
[cqgridfinity's docs](https://github.com/michaelgale/cq-gridfinity) for
the full option set.

---

## 7. Limitations

- **Concavities don't appear.** A 3-view visual hull is the intersection
  of three prisms — it cannot represent any concavity that isn't visible
  in the silhouettes (e.g. a mug's interior). For pocket-fitting that's
  usually fine; the pocket should be the object's outer envelope anyway.
- **The classical extractor needs decent contrast.** If the calibration
  square auto-detection fails, the most common causes are (a) cluttered
  scene with multiple bright quadrilaterals, (b) the square is partially
  occluded, (c) too much glare. ArUco markers on the square would be a
  natural upgrade.
- **`offset` can fail on the hull** for shapes with very sharp internal
  angles. If it does, lower `clearance_mm` (or set it to 0 and live with
  a tight pocket).
