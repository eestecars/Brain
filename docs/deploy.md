# Deploying code to the car

`scripts/deploy.sh` copies our code to the Raspberry Pi over the car's Wi-Fi.
It has three modes, and the first one changes nothing — use it first.

| Mode | What it does |
|---|---|
| `check` | verifies SSH, the remote path and python. Changes nothing |
| `pull` | the car pulls the latest `master` from GitHub |
| `rsync` | copies your working tree as it is (quick tests, not for merging) |

## Prerequisites

1. **Be on the car network.** Wi-Fi `BFMCDemoCar`, password `supersecurepassword`.
   Without it the car is not reachable at `192.168.50.1`.
2. **SSH must be enabled** on the Pi (it is on the supplied image).
3. **A key, so you are not typing a password on every deploy** (optional but worth doing):

```bash
ssh-keygen -t ed25519 -C "eestecars-deploy"   # once, press enter twice
ssh-copy-id pi@192.168.50.1                    # asks for the Pi password once
```

On Windows without `ssh-copy-id`:

```powershell
type $env:USERPROFILE\.ssh\id_ed25519.pub | ssh pi@192.168.50.1 "mkdir -p ~/.ssh && cat >> ~/.ssh/authorized_keys"
```

## First run: find the real path

The Pi image may keep the project somewhere other than `/home/pi/Brain`. Check once:

```bash
ssh pi@192.168.50.1 'ls ~'
```

Then export the path for the session (or write it into your shell profile):

```bash
export PI_PATH=/home/pi/Brain        # adjust to what you found
```

## The first test (does nothing, must pass)

```bash
./scripts/deploy.sh check
```

Expected output:

```
[deploy] car: pi@192.168.50.1:/home/pi/Brain  mode: check
[deploy] checking ssh on 192.168.50.1 ...
[deploy] checking /home/pi/Brain on the car ...
Python 3.x.x
[deploy] check finished. Nothing was changed.
```

If it fails, the message says which of the three things is wrong: network, SSH, or path.

## Deploying after that

```bash
./scripts/deploy.sh pull     # the car pulls the merged master
```

or, while testing unmerged work:

```bash
./scripts/deploy.sh rsync
```

After a deploy the script restarts the `brain` systemd unit if it exists; otherwise start Brain
manually on the car.

## Rollback

The car is a git checkout, so rolling back is one command:

```bash
ssh pi@192.168.50.1 'cd /home/pi/Brain && git reset --hard HEAD~1 && sudo systemctl restart brain'
```

For firmware there is no rollback from git alone — keep the factory image safe:
`runtime/firmware/robot_car.bin`.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `ssh ... failed` | not on the car Wi-Fi, or car is off | connect to `BFMCDemoCar`, power the car |
| `directory ... does not exist` | wrong `PI_PATH` | `ssh pi@192.168.50.1 'ls ~'` |
| `no .git in ...` | the Pi copy is not a git checkout | use `rsync`, or clone the repo on the Pi |
| `git pull failed` | local edits on the car | `ssh pi@192.168.50.1 'cd ... && git status'` |
| `rsync is not installed` | Windows Git Bash ships without rsync | use `pull`, or install rsync |
| password prompt every time | no SSH key installed | see *Prerequisites* |

## Notes

- The script never edits files on the car by hand; everything goes through git or rsync.
- `DRY_RUN=1 ./scripts/deploy.sh pull` prints what would run.
- `DEPLOY_BATCH=1` forbids password prompts, useful in scripts.
