# Architecture

Status: draft — to be completed by Aleksandar and Đorđe before 18 December 2026.

## 1. Overview

The car has two computers:

- **Raspberry Pi** — runs the Brain project (Python). Perception, planning, decision making.
- **Nucleo (STM32)** — runs the embedded platform (C++). Motor, steering, IMU, power board.

They talk over a serial link. The Brain sends speed and steering commands; the Nucleo answers with
acknowledgements and sensor readings.

## 2. Brain internal flow

```
Main
 ├── Gateway            routes messages between processes, four priority queues
 ├── Camera             captures frames (big and small resolution), records video
 ├── SerialHandler      talks to the Nucleo board
 ├── StateMachine       owns the operating modes and transitions
 ├── Sems               semaphores from V2X
 ├── Traffic            traffic communication server
 └── PCCommDemo         bridge to the dashboard on the PC
```

Queues: `Critical`, `Warning`, `General`, `Config`.
Messages are declared in `src/utils/messages/allMessages.py` (queue, owner, msgID, msgType).

## 3. Our components

To be filled in as components are added:

| Component | Package owner | Input | Output | Status |
|---|---|---|---|---|
| lane detection | Đorđe | camera frame | lateral offset, heading | prototype in `src/perception/lane/`, 100% on synthetic frames, needs the Bosch recordings |
| sign detection | Hana | camera frame | sign class | not started |
| planning / state machine | Aleksandar | lane + signs | target speed, behaviour | not started |
| control | Anđela + Đorđe | lane offset | steering, speed command | not started |

## 4. Open decisions

| Decision | Options | Owner | Deadline |
|---|---|---|---|
| ROS or plain Brain | Brain (maintained) / Brain_ROS (unmaintained) / own bridge | Aleksandar + Đorđe | 7.12.2026 |
| Model for signs | classic CV / small CNN / YOLO | Hana | 7.12.2026 |
| Camera calibration | when and with which target | Đorđe | 14.12.2026 |
