"""Classical-CV silhouette extractor.

Pipeline:
1. Otsu-threshold the photo, find the largest near-square quadrilateral
   contour — that's the calibration square.
2. Compute a homography that maps the square's four corners to a known
   metric square. Warp the whole image onto a canvas where 1 mm = N pixels.
3. Mask out the calibration square's pixels, re-threshold, take the largest
   remaining external contour. That's the object outline.
4. Convert to mm, recentre on the square's centre, flip y so up is positive.

Assumptions:
- The calibration square is the most prominent bright quadrilateral.
- The object sits in (roughly) the same plane as the square and is
  distinguishable from the background after rectification.
- The user uses a contrasting background (dark surface + white square works).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from .base import Silhouette, View


@dataclass
class OpenCVExtractor:
    """Find the calibration square, rectify, and contour the object."""

    px_per_mm: float = 10.0
    contour_epsilon_mm: float = 0.3
    square_mask_padding_mm: float = 2.0
    use_convex_hull: bool = False
    object_inverted: bool = True
    """True if object is darker than background in the rectified image."""

    def extract(
        self,
        image_path: Path,
        view: View,
        *,
        square_size_mm: float,
    ) -> Silhouette:
        img = cv2.imread(str(image_path))
        if img is None:
            raise FileNotFoundError(f"Could not read image: {image_path}")

        square_corners = self._find_square(img)
        rectified, origin_px = self._rectify(img, square_corners, square_size_mm)
        polygon_px = self._find_object(rectified, origin_px, square_size_mm)

        cx, cy = origin_px
        scale = self.px_per_mm
        polygon_mm = tuple(
            ((px - cx) / scale, -(py - cy) / scale) for px, py in polygon_px
        )
        return Silhouette(polygon=polygon_mm, view=view)

    def _find_square(self, img: np.ndarray) -> np.ndarray:
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        _, binary = cv2.threshold(
            gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU
        )
        contours, _ = cv2.findContours(
            binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )
        candidates: list[tuple[float, np.ndarray]] = []
        for c in contours:
            area = cv2.contourArea(c)
            if area < 1000:
                continue
            peri = cv2.arcLength(c, True)
            approx = cv2.approxPolyDP(c, 0.02 * peri, True)
            if len(approx) != 4:
                continue
            (_, _), (w, h), _ = cv2.minAreaRect(approx)
            if w == 0 or h == 0:
                continue
            if max(w, h) / min(w, h) > 1.5:
                continue
            candidates.append((area, approx))
        if not candidates:
            raise RuntimeError(
                "No calibration square detected. Try a darker background "
                "or check that the square is fully visible."
            )
        candidates.sort(key=lambda item: item[0], reverse=True)
        return self._order_corners(candidates[0][1].reshape(4, 2))

    @staticmethod
    def _order_corners(pts: np.ndarray) -> np.ndarray:
        pts = np.asarray(pts, dtype=np.float32)
        s = pts.sum(axis=1)
        d = np.diff(pts, axis=1).flatten()
        tl = pts[np.argmin(s)]
        br = pts[np.argmax(s)]
        tr = pts[np.argmin(d)]
        bl = pts[np.argmax(d)]
        return np.array([tl, tr, br, bl], dtype=np.float32)

    def _rectify(
        self,
        img: np.ndarray,
        src_corners: np.ndarray,
        square_size_mm: float,
    ) -> tuple[np.ndarray, tuple[float, float]]:
        size_px = square_size_mm * self.px_per_mm
        canvas = int(max(img.shape[:2]) * 1.5)
        cx, cy = canvas / 2, canvas / 2
        half = size_px / 2
        dst = np.array(
            [
                [cx - half, cy - half],
                [cx + half, cy - half],
                [cx + half, cy + half],
                [cx - half, cy + half],
            ],
            dtype=np.float32,
        )
        H = cv2.getPerspectiveTransform(src_corners, dst)
        rectified = cv2.warpPerspective(img, H, (canvas, canvas))
        return rectified, (cx, cy)

    def _find_object(
        self,
        rectified: np.ndarray,
        origin_px: tuple[float, float],
        square_size_mm: float,
    ) -> np.ndarray:
        gray = cv2.cvtColor(rectified, cv2.COLOR_BGR2GRAY)
        thresh_type = cv2.THRESH_BINARY_INV if self.object_inverted else cv2.THRESH_BINARY
        _, binary = cv2.threshold(gray, 0, 255, thresh_type + cv2.THRESH_OTSU)

        cx, cy = origin_px
        half = square_size_mm * self.px_per_mm / 2
        pad = self.square_mask_padding_mm * self.px_per_mm
        x0 = max(0, int(cx - half - pad))
        y0 = max(0, int(cy - half - pad))
        x1 = min(binary.shape[1], int(cx + half + pad))
        y1 = min(binary.shape[0], int(cy + half + pad))
        binary[y0:y1, x0:x1] = 0

        contours, _ = cv2.findContours(
            binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )
        if not contours:
            raise RuntimeError(
                "No object contour found after masking the calibration square."
            )
        contour = max(contours, key=cv2.contourArea)
        if self.use_convex_hull:
            contour = cv2.convexHull(contour)
        epsilon_px = self.contour_epsilon_mm * self.px_per_mm
        simplified = cv2.approxPolyDP(contour, epsilon_px, True)
        return simplified.reshape(-1, 2)
