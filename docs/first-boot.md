# First boot — 10 steps

Based on the official [demo guide](https://documentation.boschfuturemobility.com/data/demo.html).
Written after our first successful boot; keep it updated if anything changes.

1. **Power the system.** Connect the battery to the power board, turn the switch on. LEDs light up.
2. **Start the ESC.** Press the button once. You should hear two short beeps (motor ready) and one longer beep (ESC calibrated). The button starts flashing red.
3. **Wait for Wi-Fi.** The network `BFMCDemoCar` appears (first boot is slower).
4. **Connect.** Password: `supersecurepassword`.
5. **Open the dashboard.** Browser → `http://192.168.50.1:4200`.
6. **Wait.** The message "Backend connection lost" must disappear — the backend starts only when the page connects.
7. **Log in.** Leave the password empty, press Submit. Close the "Security Setup Required" popup.
8. **Set battery status.** `15` for sensor data, `30` for motor activation.
9. **Drive manually.** Driving mode → Manual, then W A S D, Space to brake.
10. **Stop properly.** Driving mode → Stop, battery status → `0`.

## If something does not work

| Symptom | First thing to check |
|---|---|
| No Wi-Fi network | Battery connected? Power switch on? Wait 60 s on first boot |
| Motor does not spin | Battery status must be 30, not 15 |
| "Backend connection lost" stays | Reload the page; check that you are on the car network, not on the internet |
| ESC beeps differently | Battery voltage low — charge or replace before testing |
| Dashboard opens but no camera | Camera process not enabled in the Brain main script |

## Notes

- Record the first successful boot on video — it is useful material for the report and for onboarding.
- Photograph the power board wiring before you disconnect anything.
