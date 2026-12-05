"""Tests for the lane detector on synthetic road frames.

These check the geometry of the pipeline, not real-world robustness. Real recordings from the
Bosch material are the next step before trusting the detector on the car.
"""

import numpy as np
import pytest

from src.perception.lane.lane_detector import LaneDetector
from src.perception.lane.synth_road import road_frame, road_sequence


@pytest.fixture(scope="module")
def detector():
    return LaneDetector()


def test_detects_straight_lane(detector):
    result = detector.detect(road_frame(offset_px=0.0))
    assert result["ok"] is True
    assert abs(result["offset_px"]) < 12
    assert result["confidence"] > 0.5


@pytest.mark.parametrize("offset", [-60.0, -30.0, 30.0, 60.0])
def test_offset_follows_the_lane(detector, offset):
    result = detector.detect(road_frame(offset_px=offset))
    assert result["ok"] is True
    assert np.sign(result["offset_px"]) == np.sign(offset)
    assert abs(result["offset_px"] - offset) < 15


def test_detection_rate_on_sequence(detector):
    frames = road_sequence(frames=15, drift=4.0, noise=6)
    results = [detector.detect(frame) for frame in frames]
    rate = sum(result["ok"] for result in results) / len(results)
    assert rate >= 0.9


def test_offset_increases_with_drift(detector):
    frames = road_sequence(frames=6, drift=5.0)
    offsets = [detector.detect(frame)["offset_px"] for frame in frames]
    assert offsets[-1] > offsets[0] + 10


def test_curve_is_detected(detector):
    result = detector.detect(road_frame(offset_px=0.0, curvature=0.6))
    assert result["ok"] is True
    assert abs(result["heading_deg"]) > 0


def test_blank_frame_reports_no_lane(detector):
    blank = np.full((480, 640, 3), 55, dtype=np.uint8)
    result = detector.detect(blank)
    assert result["ok"] is False
    assert result["offset_px"] == 0.0


def test_overlay_keeps_frame_size(detector):
    frame = road_frame(offset_px=10.0)
    result = detector.detect(frame)
    overlay = detector.overlay(frame, result)
    assert overlay.shape == frame.shape
    assert overlay.dtype == frame.dtype
