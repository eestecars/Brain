"""Bridge between the lane detector and the Brain message bus.

The detector knows nothing about Brain; this class is the only place that does. It is written
without importing Brain so it can be tested on its own: the caller injects a ``sender`` object
with a ``send(value)`` method (in the real car: ``messageHandlerSender(queuesList, LaneKeeping)``).

Responsibilities, in order:
  1. rate limit - never process faster than ``max_hz``, no matter how fast frames arrive
  2. confidence gate - a result below ``min_confidence`` is not published
  3. smoothing - exponential average, so the offset does not twitch frame to frame
  4. hold - if the lane is lost for a few frames, keep sending the last known offset
"""

from __future__ import annotations

import time

import numpy as np

from .lane_detector import LaneDetector


class LaneKeepingComponent:
    """Turns camera frames into signed lane offsets on the Brain message bus."""

    def __init__(self, sender=None, detector=None, min_confidence: float = 0.5,
                 max_hz: float = 10.0, hold_frames: int = 3, smoothing: float = 0.5):
        self.sender = sender
        self.detector = detector or LaneDetector()
        self.min_confidence = min_confidence
        self.max_hz = max_hz
        self.hold_frames = hold_frames
        self.smoothing = min(max(smoothing, 0.0), 1.0)
        self._last_emit = 0.0
        self._smoothed: float | None = None
        self._lost_frames = 0

    def process(self, frame: np.ndarray, now: float | None = None) -> dict:
        """Detect the lane in one frame and publish the offset when it is trustworthy."""
        now = time.monotonic() if now is None else now
        if now - self._last_emit < 1.0 / self.max_hz:
            return {"sent": False, "reason": "throttled"}

        result = self.detector.detect(frame)

        if result["ok"] and result["confidence"] >= self.min_confidence:
            self._lost_frames = 0
            if self._smoothed is None:
                self._smoothed = result["offset_px"]
            else:
                self._smoothed = (1.0 - self.smoothing) * result["offset_px"] + self.smoothing * self._smoothed
            return self._emit(self._smoothed, now, result)

        self._lost_frames += 1
        if self._smoothed is not None and self._lost_frames <= self.hold_frames:
            return self._emit(self._smoothed, now, result, held=True)

        self._smoothed = None
        return {"sent": False, "reason": "no lane", "result": result}

    def _emit(self, offset: float, now: float, result: dict, held: bool = False) -> dict:
        # LaneKeeping is declared as msgType "int" in allMessages.py
        payload = int(round(offset))
        if self.sender is not None:
            self.sender.send(payload)
        self._last_emit = now
        return {"sent": True, "value": payload, "held": held, "result": result}
