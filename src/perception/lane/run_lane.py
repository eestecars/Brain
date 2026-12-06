"""Run lane detection on a video, an image or synthetic frames and report the detection rate.

Examples:
    python -m src.perception.lane.run_lane --source synthetic --frames 60
    python -m src.perception.lane.run_lane --source recordings/track.mp4 --out out/
    python -m src.perception.lane.run_lane --source frame.png --show

The detection rate is the number the team reports: it says how often the pipeline found both
lane lines. Anything under 80% is not ready for the car.
"""

from __future__ import annotations

import argparse
import pathlib
import sys

import cv2
import numpy as np

from .lane_detector import LaneDetector
from .synth_road import road_sweep


def frames_from(source: str, limit: int | None, detector: LaneDetector):
    if source == "synthetic":
        yield from road_sweep(frames=limit or 60, amplitude=50.0, noise=5)
        return

    path = pathlib.Path(source)
    if not path.exists():
        sys.exit(f"no such file: {path}")

    if path.suffix.lower() in {".png", ".jpg", ".jpeg", ".bmp"}:
        image = cv2.imread(str(path))
        if image is None:
            sys.exit(f"cannot read image: {path}")
        yield image
        return

    capture = cv2.VideoCapture(str(path))
    if not capture.isOpened():
        sys.exit(f"cannot open video: {path}")
    count = 0
    while True:
        ok, frame = capture.read()
        if not ok:
            break
        yield frame
        count += 1
        if limit and count >= limit:
            break
    capture.release()


def main() -> int:
    parser = argparse.ArgumentParser(description="Lane detection report")
    parser.add_argument("--source", default="synthetic", help="synthetic, an image or a video file")
    parser.add_argument("--frames", type=int, default=None, help="stop after N frames")
    parser.add_argument("--out", default=None, help="directory for annotated frames")
    parser.add_argument("--every", type=int, default=30, help="save every Nth annotated frame")
    parser.add_argument("--show", action="store_true", help="open a window (not on the car)")
    args = parser.parse_args()

    detector = LaneDetector()
    out_dir = pathlib.Path(args.out) if args.out else None
    if out_dir:
        out_dir.mkdir(parents=True, exist_ok=True)

    total = detected = 0
    offsets: list[float] = []
    headings: list[float] = []

    for index, frame in enumerate(frames_from(args.source, args.frames, detector)):
        result = detector.detect(frame)
        total += 1
        if result["ok"]:
            detected += 1
            offsets.append(result["offset_px"])
            headings.append(result["heading_deg"])

        if out_dir and index % args.every == 0:
            cv2.imwrite(str(out_dir / f"lane_{index:05d}.png"), detector.overlay(frame, result))

        if args.show:
            cv2.imshow("lane", detector.overlay(frame, result))
            if cv2.waitKey(1) & 0xFF == 27:
                break

    if args.show:
        cv2.destroyAllWindows()

    if total == 0:
        sys.exit("no frames read")

    rate = 100.0 * detected / total
    print(f"frames          : {total}")
    print(f"lane found      : {detected} ({rate:.1f}%)")
    if offsets:
        print(f"offset px  mean : {np.mean(offsets):+.1f}  min {np.min(offsets):+.1f}  max {np.max(offsets):+.1f}")
        print(f"heading deg mean: {np.mean(headings):+.1f}")
    print("VERDICT         : " + ("ready for testing on the car" if rate >= 80 else "not ready, tune or improve"))

    return 0 if rate >= 80 else 1


if __name__ == "__main__":
    raise SystemExit(main())
