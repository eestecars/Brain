# Running the Brain locally (without the car)

Tested on Windows 11 with Python 3.13 and Node 22. Works with no hardware attached.

## 1. Clone with the submodule

`src/data` is a git submodule (ECC-BFMC/Shared, branch `data`). Without it the application
fails with `ModuleNotFoundError: No module named 'src.data.TrafficCommunication'`.

```bash
git clone --recurse-submodules https://github.com/eestecars/Brain.git
```

Already cloned? Run this once:

```bash
git submodule update --init --recursive
```

## 2. Python dependencies

```bash
python -m venv .venv
.venv\Scripts\activate.bat      # Windows cmd
pip install -r requirements.txt
```

On PowerShell use `.venv\Scripts\Activate.ps1`. If activation is blocked, either run
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, or skip the venv entirely and
install with `pip install -r requirements.txt` (packages go to the user site).

## 3. Start the backend

```bash
python main.py --dev
```

`--dev` mocks the NUCLEO serial link and serves offline camera frames, so nothing is sent to a
real motor and no camera is needed. Expected log lines: `Camera initialized successfully`,
`Connected to /dev/ttyACM0` (a mock), `Starting in DEFAULT mode`, and the dashboard process
starting on port **5005**.

## 4. Start the dashboard

In a second terminal:

```bash
cd src/dashboard/frontend
npm install
npm start
```

Open <http://localhost:4200>. Login: **leave the password empty** and press Submit.
Close the "Security Setup Required" popup — it reappears until a password is set in
`src/dashboard/frontend/src/app/app.component.ts`.

The frontend talks to `http://<hostname>:5005` directly, so the backend must be running before
the dashboard shows anything but a dark empty page.

## Known behaviour (not errors)

| Symptom | Meaning |
|---|---|
| `websockets ... server rejected WebSocket connection: HTTP 500` repeated | Traffic (V2X) client without `TRAFFIC_DEVICE_TOKEN`; it stops by itself |
| `PRESRL C!!!` / `TIME: 00:10` on start | Intro banner from `BigPrint` |
| Dark blue page at :4200 | Backend on 5005 is not running |
| `No module named 'src.data...'` | The submodule is not initialised (step 1) |

## Ports

| Port | What |
|---|---|
| 5005 | Brain backend (Flask + WebSocket) |
| 4200 | Dashboard (Angular dev server) |
