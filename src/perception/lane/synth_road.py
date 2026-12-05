"""Synthetic road frames for testing the lane detector without a camera.

The road is drawn in bird's-eye coordinates and then warped into the camera view with the
inverse of the detector's own perspective matrix. That makes it a round-trip test of the
geometry (threshold -> warp -> fit -> offset) with a known answer.

It is not a substitute for the Bosch recordings: it says nothing about shadows, glare, worn
paint or the real camera lens.
"""

from __future__ import annotations

import cv2
import numpy as np

from .lane_detector import DEFAULT_HEIGHT, DEFAULT_WIDTH, LaneDetector


def road_frame(offset_px: float = 0.0, curvature: float = 0.0,
               width: int = DEFAULT_WIDTH, height: int = DEFAULT_HEIGHT,
               line_width: int = 10, noise: int = 0, seed: int = 0,
               inverse_matrix: np.ndarray | None = None) -> np.ndarray:
    """A perspective view of a two-lane road.

    ``offset_px`` is where the lane centre sits in bird's-eye pixels relative to the image
    centre: positive means the lane is to the right, i.e. the car is left of centre.
    ``curvature`` bends the lane to the right (positive) or left (negative).
    """
    inverse = LaneDetector(width=width, height=height).inverse if inverse_matrix is None else inverse_matrix

    bird = np.zeros((height, width, 3), dtype=np.uint8)
    lane_half = width * 0.18
    for side in (-1, 1):
        points = []
        for t in np.linspace(0.0, 1.0, 60):
            y = int(height - t * height)
            bend = curvature * (t ** 2) * 60.0
            x = width / 2 + side * lane_half + offset_px + bend
            points.append([int(x), y])
        poly = np.array(points, dtype=np.int32).reshape(-1, 1, 2)
        cv2.polylines(bird, [poly], isClosed=False, color=(235, 235, 235), thickness=line_width)

    camera_view = cv2.warpPerspective(bird, inverse, (width, height))

    frame = np.full((height, width, 3), 55, dtype=np.uint8)
    mask = camera_view.any(axis=2)
    frame[mask] = camera_view[mask]

    if noise:
        rng = np.random.default_rng(seed)
        grain = rng.integers(-noise, noise + 1, frame.shape, dtype=np.int16)
        frame = np.clip(frame.astype(np.int16) + grain, 0, 255).astype(np.uint8)
    return frame


def road_sequence(frames: int = 20, drift: float = 3.0, **kwargs) -> list[np.ndarray]:
    """A short sequence where the camera drifts ``drift`` pixels per frame."""
    return [road_frame(offset_px=drift * i, seed=i, **kwargs) for i in range(frames)]


def road_sweep(frames: int = 60, amplitude: float = 50.0, **kwargs) -> list[np.ndarray]:
    """A sequence where the camera sways left and right, like a car correcting its line."""
    offsets = [amplitude * np.sin(2 * np.pi * i / frames) for i in range(frames)]
    return [road_frame(offset_px=float(offset), seed=i, **kwargs) for i, offset in enumerate(offsets)]
