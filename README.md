# EESTECars — BFMC 2027

Team **EESTECars** repository for the [Bosch Future Mobility Challenge](https://boschfuturemobility.com/).
We build autonomous driving algorithms on the 1/10 scale vehicle provided by Bosch.

- Competition documentation: https://documentation.boschfuturemobility.com/
- Team mentor: prof. Marija Novičić (School of Electrical Engineering, Belgrade)
- Team: Lana Jovičić Istek (lead), Hana Mijatović, Anđela Janković, Aleksandar Cvetković, Đorđe Rudinac

## Repository structure

Required by the competition regulation — do not rename these folders:

```
monitoring/          project plan, architecture notes, decisions
Project status/      status reports and the report PDFs sent to Bosch
src/                 our code (Brain components, helpers, scripts)
docs/                setup notes, checklists, onboarding
scripts/             deploy and helper scripts
comms/               outgoing email and forum message drafts
README.md            this file
CONTRIBUTING.md      how we work (branches, pull requests, review)
```

## What is provided vs what we write

| Provided by Bosch | Written by us |
|---|---|
| Assembled 1/10 car, camera, IMU, power board | Perception: lane, signs, pedestrians, obstacles |
| Brain project (Python, Raspberry Pi) | Planning: state machine, parking, junctions |
| Embedded platform firmware (Nucleo, C++) | Control: PID, pure pursuit |
| Gazebo simulator, V2X services | Integration, testing, reports, videos |

Everything in `src/` extends the Brain project. Read `docs/onboarding.md` first.

## Quick start

1. Read the [demo guide](https://documentation.boschfuturemobility.com/data/demo.html) and follow `docs/first-boot.md`.
2. Connect to the car Wi-Fi `BFMCDemoCar`, open `http://192.168.50.1:4200`, set battery status to 15 (sensors) or 30 (motor).
3. Deploy code with `scripts/deploy.sh` (see the file header for the required environment variables).

## Status

Phase 1 — report 1 due **21 December 2026, 22:59 CET**. Goal: the car is driven by our starter code, camera frame reaches the Brain, and the 5 minute video is submitted.

See `Project status/` for the latest status.

## About the provided Brain project

`Brain` is the Bosch-provided Python project that runs on the Raspberry Pi. It provides a
service architecture with four prioritised message queues, a camera driver, a serial link to the
Nucleo board, a state machine, and the V2X API. Our work extends it in `src/`.

Documentation: https://documentation.boschfuturemobility.com/data/brain.html
