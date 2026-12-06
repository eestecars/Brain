# Wiring lane detection into the Brain

The detector (`lane_detector.py`) and the component (`lane_component.py`) are deliberately free of
Brain imports, so they can be tested on a laptop. This page says how they attach to the real car.

## The three pieces

| Piece | What it gives you |
|---|---|
| `SharedFrameReader(name=CAMERA_MAIN_SHM_NAME).readLatest()` | the newest camera frame as `(frame, timestamp, seq)` |
| `LaneKeepingComponent(sender=...)` | offset in pixels, rate limited, smoothed, gated by confidence |
| `messageHandlerSender(queuesList, LaneKeeping)` | publishes on the General queue, as the dashboard expects |

Constants live in `src/utils/sharedFrameBuffer.py`:

```
CAMERA_SHM_NAME      = "bfmc_camera_lores"   LORES_FRAME_SHAPE = (270, 512, 3)
CAMERA_MAIN_SHM_NAME = "bfmc_camera_main"    MAIN_FRAME_SHAPE  = (1080, 2048, 3)
```

Use the **lores** stream for detection on the Pi: 512x270 is enough for white tape and costs a
quarter of the processing. The detector resizes whatever it gets to its own 640x480 geometry.

## Minimal wiring

```python
from src.utils.sharedFrameBuffer import CAMERA_SHM_NAME, LORES_FRAME_SHAPE, SharedFrameReader
from src.utils.messages.allMessages import LaneKeeping
from src.utils.messages.messageHandlerSender import messageHandlerSender
from src.perception.lane.lane_component import LaneKeepingComponent

reader = SharedFrameReader(name=CAMERA_SHM_NAME, shape=LORES_FRAME_SHAPE)
component = LaneKeepingComponent(sender=messageHandlerSender(queuesList, LaneKeeping))

# once per camera frame, inside the consumer process/thread
latest = reader.readLatest()
if latest is not None:
    frame, timestamp, seq = latest
    component.process(frame)
```

`readLatest()` returns `None` while the writer has not published yet, so the `None` check matters
at startup.

## How it is wired in this repository

Instead of editing `threadCamera.py`, lane keeping runs as its own process, which keeps the
capture loop untouched:

| File | Role |
|---|---|
| `lane_process.py` | `processLaneKeeping(WorkerProcess)`: subscribes to `serialCamera`, owns one thread |
| `lane_thread.py` | `threadLaneKeeping(ThreadWithStop)`: notification -> shared frame -> detector -> publish |
| `lane_component.py` | rate limit, confidence gate, smoothing, hold |

It is registered in `main.py` behind a flag, so the default behaviour is unchanged:

```bash
python main.py --dev --lane
```

What to look for in the log, every 100 frames:

```
[ Lane Keeping ] : INFO - lane: 500 frames, 120 published, last offset -3
```

In `--dev` the simulated camera returns black frames with the word OFFLINE, so the count of
published messages stays at 0 — that is expected. The number that matters here is the frame count:
it proves the notification path, the shared memory read and the detector all run without blocking
the camera.

## What is *not* done yet

- `metres_per_pixel = 0.0024` is a guess; measure it on the car (known lane width, pixels at a
  known row) before trusting `offset_m`.
- No temporal check for a *broken* lane (crossings, junctions); the component only holds the last
  value for `hold_frames` frames.
- No steering yet. The offset is published on the bus; the PID that consumes it is the next step.
- The process does not yet listen for state changes, so it runs in every driving mode.
