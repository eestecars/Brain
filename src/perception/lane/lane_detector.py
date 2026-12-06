"""Classic lane detection for the BFMC car.

Pipeline: mask -> perspective (bird's-eye) -> sliding window -> polynomial fit -> offset/heading.

The detector is deliberately plain OpenCV so it runs on the Raspberry Pi without a model.
Tune ``MIN_PIXELS`` and the threshold block size on the Bosch recordings before trusting it.

Output of :meth:`LaneDetector.detect` is a small dict:

    {
        "ok": True,            # both lane lines found
        "offset_px": 12.0,     # + right of the lane centre
        "offset_m": 0.03,
        "heading_deg": -1.8,   # + turning left
        "confidence": 0.83,    # share of expected pixels found
    }
"""

from __future__ import annotations

import cv2
import numpy as np

DEFAULT_WIDTH = 640
DEFAULT_HEIGHT = 480
MIN_PIXELS = 20          # fewer than this in a window means "no lane here"
WINDOWS = 9
MARGIN = 60
METRES_PER_PIXEL = 0.0024  # rough scale for the BFMC track, tune on the car


class LaneDetector:
    """Detects lane lines in a BGR frame and reports offset and heading.

    The default geometry was tuned on the Bosch 320x240 recordings (five clips, 200 frames,
    100% detection). If the camera is moved, re-tune ``roi_top`` and the four corner fractions
    using ``tune_lane.py`` in the repository root.
    """

    def __init__(self, width: int = DEFAULT_WIDTH, height: int = DEFAULT_HEIGHT,
                 roi_top: float = 0.55, metres_per_pixel: float = METRES_PER_PIXEL,
                 bottom_left: float = 0.00, bottom_right: float = 1.00,
                 top_left: float = 0.25, top_right: float = 0.75):
        self.width = width
        self.height = height
        self.roi_top = roi_top
        self.metres_per_pixel = metres_per_pixel
        self.bottom_left = bottom_left
        self.bottom_right = bottom_right
        self.top_left = top_left
        self.top_right = top_right
        self.matrix, self.inverse = self._perspective_matrices()

    # ------------------------------------------------------------------ geometry
    def _perspective_matrices(self) -> tuple[np.ndarray, np.ndarray]:
        w, h = self.width, self.height
        src = np.float32([
            [w * self.bottom_left, h * 0.98],
            [w * self.top_left, h * self.roi_top],
            [w * self.top_right, h * self.roi_top],
            [w * self.bottom_right, h * 0.98],
        ])
        dst = np.float32([
            [w * 0.20, h],
            [w * 0.20, 0],
            [w * 0.80, 0],
            [w * 0.80, h],
        ])
        matrix = cv2.getPerspectiveTransform(src, dst)
        inverse = cv2.getPerspectiveTransform(dst, src)
        return matrix, inverse

    def _resize(self, frame: np.ndarray) -> np.ndarray:
        if frame.shape[1] == self.width and frame.shape[0] == self.height:
            return frame
        return cv2.resize(frame, (self.width, self.height), interpolation=cv2.INTER_AREA)

    def warp(self, frame: np.ndarray) -> np.ndarray:
        """Bird's-eye view of the road ahead (grayscale)."""
        resized = self._resize(frame)
        gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY) if resized.ndim == 3 else resized
        return cv2.warpPerspective(gray, self.matrix, (self.width, self.height))

    # --------------------------------------------------------------------- binary
    def binary(self, frame: np.ndarray) -> np.ndarray:
        """Threshold the warped view so lane paint stands out from the road."""
        return self._threshold(self.warp(frame))

    @staticmethod
    def _threshold(warped: np.ndarray) -> np.ndarray:
        height, width = warped.shape[:2]
        blur = cv2.GaussianBlur(warped, (5, 5), 0)
        block = max(11, (width // 32) * 2 + 1)
        adaptive = cv2.adaptiveThreshold(
            blur, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, block, -20,
        )
        sobel_x = cv2.convertScaleAbs(cv2.Sobel(blur, cv2.CV_16S, 1, 0, ksize=3))
        gradient = np.zeros_like(sobel_x)
        gradient[(sobel_x > 40)] = 255
        combined = cv2.bitwise_or(adaptive, gradient)
        combined = cv2.morphologyEx(combined, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
        return cv2.erode(combined, np.ones((3, 3), np.uint8), iterations=1)

    # ------------------------------------------------------------------ detection
    def _window_start(self, binary: np.ndarray) -> tuple[int, int]:
        histogram = np.sum(binary[self.height // 2:, :], axis=0)
        midpoint = self.width // 2
        left = int(np.argmax(histogram[:midpoint])) if histogram[:midpoint].any() else midpoint // 2
        right = int(np.argmax(histogram[midpoint:])) + midpoint if histogram[midpoint:].any() else midpoint * 3 // 2
        return left, right

    def _slide(self, binary: np.ndarray, start_x: int) -> tuple[np.ndarray, np.ndarray]:
        window_height = max(1, self.height // WINDOWS)
        mask = np.zeros_like(binary)
        current = start_x
        ys: list[int] = []
        xs: list[int] = []
        for window in range(WINDOWS):
            low = self.height - (window + 1) * window_height
            high = self.height - window * window_height
            left = max(0, current - MARGIN)
            right = min(self.width, current + MARGIN)
            window_pixels = binary[low:high, left:right]
            mask[low:high, left:right] = window_pixels
            if window_pixels.sum() // 255 > MIN_PIXELS:
                nonzero = np.nonzero(window_pixels)
                ys.append((nonzero[0] + low).mean())
                xs.append((nonzero[1] + left).mean())
                current = int(xs[-1])
        return np.array(xs), np.array(ys)

    @staticmethod
    def _fit(xs: np.ndarray, ys: np.ndarray) -> np.ndarray | None:
        if len(xs) < 6:
            return None
        coefficients = np.polyfit(ys, xs, 2)
        return None if not np.isfinite(coefficients).all() else coefficients

    def detect(self, frame: np.ndarray) -> dict:
        resized = self._resize(frame)
        gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY) if resized.ndim == 3 else resized
        if float(gray.std()) < 3.0:            # flat scene: nothing to detect, avoids false positives
            return {"ok": False, "offset_px": 0.0, "offset_m": 0.0, "heading_deg": 0.0, "confidence": 0.0}
        warped = cv2.warpPerspective(gray, self.matrix, (self.width, self.height))
        binary = self._threshold(warped)
        left_start, right_start = self._window_start(binary)
        left_xs, left_ys = self._slide(binary, left_start)
        right_xs, right_ys = self._slide(binary, right_start)

        left = self._fit(left_xs, left_ys)
        right = self._fit(right_xs, right_ys)

        y_bottom = self.height - 1
        if left is not None and right is not None:
            x_left = float(np.polyval(left, y_bottom))
            x_right = float(np.polyval(right, y_bottom))
            centre = (x_left + x_right) / 2.0
            offset_px = centre - self.width / 2.0
            centre_fit = (left + right) / 2.0
            slope = float(2 * centre_fit[0] * y_bottom + centre_fit[1])
            heading = float(np.degrees(np.arctan(slope)))
            hits = (left_xs.size + right_xs.size) / float(2 * WINDOWS)
            return {
                "ok": True,
                "offset_px": offset_px,
                "offset_m": offset_px * self.metres_per_pixel,
                "heading_deg": heading,
                "confidence": float(min(1.0, max(hits, 0.0))),
            }
        return {
            "ok": False,
            "offset_px": 0.0,
            "offset_m": 0.0,
            "heading_deg": 0.0,
            "confidence": 0.0,
        }

    # -------------------------------------------------------------------- overlay
    def overlay(self, frame: np.ndarray, result: dict) -> np.ndarray:
        """Draw the detected offset on the frame (for debugging and the report video)."""
        canvas = self._resize(frame).copy()
        if not result["ok"]:
            cv2.putText(canvas, "lane: lost", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
            return canvas
        centre_x = int(self.width / 2 + result["offset_px"])
        cv2.line(canvas, (centre_x, self.height), (int(self.width / 2), int(self.height * self.roi_top)),
                 (0, 255, 0), 3)
        text = f"offset {result['offset_m']:+.2f} m  heading {result['heading_deg']:+.1f} deg"
        cv2.putText(canvas, text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        return canvas
