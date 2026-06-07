"""Wire three photos → silhouettes → visual hull → Gridfinity bin.

Run from the project root:

    uv run python src/model_generator/main.py

Edit the paths and parameters in ``main()`` for your photos, or import
``generate_bin`` and call it from your own script.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from build123d import Part, export_stl
from ocp_vscode import show

from .hull import visual_hull
from .bin import make_bin
from .silhouette import OpenCVExtractor, Silhouette, SilhouetteExtractor, View


@dataclass
class BinResult:
    hull: Part
    bin: Part


def generate_bin(
    *,
    top_image: Path,
    front_image: Path,
    side_image: Path,
    square_size_mm: float = 50.0,
    extractor: SilhouetteExtractor | None = None,
    clearance_mm: float = 1.0,
    lip_inset_mm: float = 1.0,
    units: tuple[int, int, int] | None = None,
) -> BinResult:
    ext = extractor or OpenCVExtractor()
    sources = [
        (View.TOP, top_image),
        (View.FRONT, front_image),
        (View.SIDE, side_image),
    ]
    silhouettes: list[Silhouette] = [
        ext.extract(Path(path), view, square_size_mm=square_size_mm)
        for view, path in sources
    ]
    hull = visual_hull(silhouettes)
    bin_part = make_bin(
        hull,
        units=units,
        clearance_mm=clearance_mm,
        lip_inset_mm=lip_inset_mm,
    )
    return BinResult(hull=hull, bin=bin_part)


def main() -> None:
    project_root = Path(__file__).resolve().parent.parent.parent
    photos = project_root / "photos"

    result = generate_bin(
        top_image=photos / "top.jpg",
        front_image=photos / "front.jpg",
        side_image=photos / "side.jpg",
        square_size_mm=50.0,
        clearance_mm=1.0,
        lip_inset_mm=1.0,
    )

    show(result.bin)

    output = project_root / "models" / "generated_bin.stl"
    export_stl(result.bin, str(output))
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
