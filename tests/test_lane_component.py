"""Tests for the bridge between the lane detector and the Brain message bus."""

import numpy as np
import pytest

from src.perception.lane.lane_component import LaneKeepingComponent
from src.perception.lane.lane_detector import LaneDetector
from src.perception.lane.synth_road import road_frame


class FakeSender:
    def __init__(self):
        self.values = []

    def send(self, value):
        self.values.append(value)


@pytest.fixture()
def sender():
    return FakeSender()


@pytest.fixture()
def component(sender):
    return LaneKeepingComponent(sender=sender, detector=LaneDetector(), max_hz=1000.0)


def test_publishes_an_integer_offset(component, sender):
    component.process(road_frame(offset_px=40.0), now=1.0)
    assert len(sender.values) == 1
    assert isinstance(sender.values[0], int)
    assert sender.values[0] > 0


def test_negative_offset_is_negative(component, sender):
    component.process(road_frame(offset_px=-40.0), now=1.0)
    assert sender.values[0] < 0


def test_rate_limit_drops_frames(sender):
    slow = LaneKeepingComponent(sender=sender, detector=LaneDetector(), max_hz=10.0)
    frame = road_frame(offset_px=10.0)
    for i in range(10):
        slow.process(frame, now=1.0 + i * 0.01)   # 100 fps of input
    assert len(sender.values) == 1                 # only the first one got through


def test_blank_frame_publishes_nothing(component, sender):
    blank = np.full((480, 640, 3), 55, dtype=np.uint8)
    result = component.process(blank, now=1.0)
    assert result["sent"] is False
    assert sender.values == []


def test_holds_last_offset_for_a_few_frames(component, sender):
    component.process(road_frame(offset_px=30.0), now=1.0)
    blank = np.full((480, 640, 3), 55, dtype=np.uint8)
    held = component.process(blank, now=2.0)
    assert held["sent"] is True
    assert held["held"] is True
    assert held["value"] == sender.values[0]


def test_stops_holding_after_the_limit(sender):
    component = LaneKeepingComponent(sender=sender, detector=LaneDetector(), max_hz=1000.0, hold_frames=1)
    component.process(road_frame(offset_px=30.0), now=1.0)
    blank = np.full((480, 640, 3), 55, dtype=np.uint8)
    component.process(blank, now=2.0)
    after = component.process(blank, now=3.0)
    assert after["sent"] is False
    assert len(sender.values) == 2   # first frame plus one held frame


def test_smoothing_reduces_a_step(component, sender):
    component.process(road_frame(offset_px=0.0), now=1.0)
    for i in range(5):
        component.process(road_frame(offset_px=80.0), now=2.0 + i)
    # with smoothing 0.5 the published value lags behind the raw 80 and never overshoots it
    assert 0 < sender.values[-1] <= 80
