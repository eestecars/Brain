"""Compare binarisation strategies for the lane detector on the real recordings."""

import glob
import sys

import cv2
import numpy as np

sys.path.insert(0, ".")

import src.perception.lane.lane_detector as lane_module
from src.perception.lane.lane_detector import LaneDetector

CLIPS = sorted(glob.glob("recordings/*.mp4"))
MAX_FRAMES = 40


def frames_of(limit=MAX_FRAMES):
    out = []
    for path in CLIPS:
        cap = cv2.VideoCapture(path)
        while len(out) < limit * (CLIPS.index(path) + 1):
            ok, frame = cap.read()
            if not ok:
                break
            out.append(frame)
        cap.release()
    return out


def make_binary(strategy, threshold=170, tophat=60):
    def binary(self, frame):
        warped = self.warp(frame)
        blur = cv2.GaussianBlur(warped, (5, 5), 0)
        if strategy == "adaptive":
            block = max(11, (self.width // 32) * 2 + 1)
            out = cv2.adaptiveThreshold(blur, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, block, -20)
        elif strategy == "fixed":
            _, out = cv2.threshold(blur, threshold, 255, cv2.THRESH_BINARY)
        elif strategy == "tophat":
            kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (15, 15))
            top = cv2.morphologyEx(blur, cv2.MORPH_TOPHAT, kernel)
            _, out = cv2.threshold(top, tophat, 255, cv2.THRESH_BINARY)
        elif strategy == "fixed_or_tophat":
            _, fixed = cv2.threshold(blur, threshold, 255, cv2.THRESH_BINARY)
            kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (15, 15))
            top = cv2.morphologyEx(blur, cv2.MORPH_TOPHAT, kernel)
            _, top_bin = cv2.threshold(top, tophat, 255, cv2.THRESH_BINARY)
            out = cv2.bitwise_or(fixed, top_bin)
        else:
            raise ValueError(strategy)
        out = cv2.morphologyEx(out, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        return cv2.erode(out, np.ones((3, 3), np.uint8), iterations=1)
    return binary


def main():
    frames = frames_of()
    print(f"{len(frames)} frames from {len(CLIPS)} clips")

    results = []
    for strategy in ("adaptive", "fixed", "tophat", "fixed_or_tophat"):
        for threshold in (140, 160, 180, 200):
            for tophat in (30, 50, 70):
                if strategy == "adaptive" and (threshold != 140 or tophat != 30):
                    continue
                detector = LaneDetector(roi_top=0.55, bottom_left=0.0, bottom_right=1.0,
                                        top_left=0.35, top_right=0.65)
                detector.binary = make_binary(strategy, threshold, tophat).__get__(detector, LaneDetector)
                hits = sum(detector.detect(frame)["ok"] for frame in frames)
                results.append((hits / len(frames), strategy, threshold, tophat))

    results.sort(reverse=True)
    for rate, strategy, threshold, tophat in results[:12]:
        print(f"{rate*100:5.1f}%  {strategy:16s} threshold={threshold:3d} tophat={tophat:3d}")


if __name__ == "__main__":
    lane_module.MIN_PIXELS = 20
    main()
