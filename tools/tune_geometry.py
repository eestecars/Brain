"""One-off tuning helper: grid search over lane detector geometry on the real recordings."""

import glob
import sys

import cv2

sys.path.insert(0, ".")

import src.perception.lane.lane_detector as lane_module
from src.perception.lane.lane_detector import LaneDetector

CLIPS = sorted(glob.glob("recordings/*.mp4"))
MAX_FRAMES = 40


def load_frames(path, limit=MAX_FRAMES):
    cap = cv2.VideoCapture(path)
    frames = []
    while len(frames) < limit:
        ok, frame = cap.read()
        if not ok:
            break
        frames.append(frame)
    cap.release()
    return frames


def main():
    frames = []
    for path in CLIPS:
        frames.extend(load_frames(path))
    print(f"{len(CLIPS)} clips, {len(frames)} frames")

    results = []
    for min_pixels in (20, 40, 80):
        lane_module.MIN_PIXELS = min_pixels
        for roi_top in (0.55, 0.62, 0.70, 0.78):
            for bottom in ((0.0, 1.0), (0.05, 0.95), (0.10, 0.90)):
                for top in ((0.42, 0.58), (0.35, 0.65)):
                    detector = LaneDetector(roi_top=roi_top, bottom_left=bottom[0], bottom_right=bottom[1],
                                            top_left=top[0], top_right=top[1])
                    hits = sum(detector.detect(frame)["ok"] for frame in frames)
                    results.append((hits / len(frames), min_pixels, roi_top, bottom, top))

    results.sort(reverse=True)
    print(f"{'rate':>6} {'min_px':>6} {'roi_top':>7} {'bottom':>14} {'top':>14}")
    for rate, min_pixels, roi_top, bottom, top in results[:12]:
        print(f"{rate*100:5.1f}% {min_pixels:6d} {roi_top:7.2f} {str(bottom):>14} {str(top):>14}")


if __name__ == "__main__":
    main()
