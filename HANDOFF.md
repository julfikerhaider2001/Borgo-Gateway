# Handoff: ECM50-A07 gateway bench test

State on 2026-12-11. For whoever picks up the bench test next (a person or a Claude session).
Read `README.md` (board, pin map, firmware) and `TESTING.md` (gate plan, criteria, results) as well.

## Where it stands

| Gate | Result | Commit |
|---|---|---|
| 0 Preconditions | PASS | `4ad5b53` |
| 1 Board health (on-board only) | PASS (G1.8 criterion revised and accepted by the owner) | `1510782` |
| 2 Wi-Fi uplink | **FAIL**: G2.2, no IP address | `90a9579` |
| 3 MQTT link, 4 Deploy program, 5 Smoke test with HA end device, 6 Write-up | not started | |
| 7 PSRAM firmware, 8 LoRa end device | later | |

Do not start a gate until the owner writes `GATE N APPROVED` for the previous one.

**Gate 2 failure.** The gateway hears the configured access point (2.4 GHz channel 3, about -74 dBm,
WPA2), but never gets an IP address at 8, 11 or 13 dBm. `status()` stays at 1001 (connecting). Likely
causes, not yet told apart:
1. Its transmit signal is too weak with no antenna fitted (the main suspect).
2. The password in `secrets.py` is wrong.
3. A router setting is blocking it (MAC filter, WPA3-only or PMF required).

**The owner must pick the next step:**
- **A.** One connect attempt at 8 dBm with `wlan.config(reconnects=2)`, so that `status()` gives the
  reason. 202 or 204 means the password. 200 or 203 means the radio link. ASSUMED: these values are
  MicroPython's constants.
- **B.** A phone hotspot set to 2.4 GHz and WPA2, right next to the gateway. The owner enters its
  details in `secrets.py`.
- **Long term:** fit a 2.4 GHz SMA antenna (not RP-SMA).

Once the gateway has an IP, re-run `bench/gate2_a_connect.py` to `gate2_e_stability.py`.

## Board state now

- Firmware: Ebyte `ECM50_firmware_251017` (MicroPython v1.26.0-preview). Unchanged, never reflashed.
- Files on the board: `/boot.py` (factory, untouched) and `/secrets.py` (Wi-Fi settings, kept for Gate 4).
- Wi-Fi, BLE and Ethernet are off. LoRa M1 = 0 (normal mode). The relays have never been driven.

## Safety rules (no antennas are fitted)

- Never transmit on LoRa. Write to UART2 only while M1 (GPIO41) = 1, which is config mode and never
  transmits.
- Wi-Fi transmit power stays at 13 dBm or below. BLE scans are passive only.
- On the public broker `broker.hivemq.com`, relay commands stay off: remote commands only blink the WIFI LED.
- Never read or print `gateway_test/secrets.py`, and never commit Wi-Fi names or passwords. Upload it
  only with `mpput.ps1`.
- Report before every `git push` and wait for the owner's go-ahead.

## How to work on the bench (Windows PC ALIFS_PC)

- The gateway is on **COM3** (CH340), 115200 baud.
- `bench/tools/mpexec.ps1 -CodeFile x.py`: runs a MicroPython file over raw REPL.
- `bench/tools/mpput.ps1 -LocalPath ... -RemotePath /x.py`: uploads a file and checks it by SHA-256.
  It never prints the file's contents.
- `bench/tools/mpreset.ps1`: hard reset.
- Run them from Git Bash with `MSYS_NO_PATHCONV=1 powershell.exe -NoProfile -ExecutionPolicy Bypass -File ...`.
  Without `MSYS_NO_PATHCONV=1`, Git Bash rewrites `/x.py` into a Windows path.
- PowerShell 5.1 has no `` `x01 `` escape: use `[char]1` for raw-REPL control bytes.
- The PC's Python is broken (`py` points to a missing `C:\Python312`). Use Thonny or the PowerShell
  tools instead.
- Mosquitto 2.1.4 is in `C:\Program Files\mosquitto` (`mosquitto_pub`, `mosquitto_sub`). The
  installer also added a `mosquitto` Windows service that listens only on 127.0.0.1:1883. It isn't used
  for this test.
- Topic root: `borgo/ecm50/14c19fc14e50/`.

## Worth knowing

- **G1.8 memory figure:** `gc.mem_free()` includes memory the ESP-IDF heap can still add. The Wi-Fi,
  BLE and Ethernet drivers each take memory once per boot and keep it, leaving about 124 KB free with
  Wi-Fi and BLE both used. So compare across repeated radio cycles, not before and after the first one.
- The factory firmware doesn't use the 8 MB PSRAM. The `260717` image (octal-SPIRAM) should. Flashing
  it erases `/secrets.py` and any program on the board.
- The gateway's LoRa module is on Ebyte's factory settings: 433.125 MHz, address 0, 2.4 kbps, 22 dBm,
  transparent mode. An E22-400T22D left on its defaults talks to it with no setup.
- Ebyte's sample scripts have bugs (listed in `README.md`). Don't copy the fixed MAC in `eth.py`.

## Open items

- Owner decision: A or B for Gate 2 (above).
- Gate 1 results in `TESTING.md` list nearby network names. Hiding them was proposed and not yet decided.
- The kit's antenna is missing: get a 2.4 GHz SMA antenna and a 433 MHz one.
- Gate 5 end device: an ESP32 DevKit V1 from the owner's Home Assistant nodes, with custom firmware
  that talks to HiveMQ directly.
- Whether 433 MHz at 22 dBm is allowed under BTRC rules: UNKNOWN. Check before any field use.
- This repo is on the owner's personal GitHub, because their account can't create repos in Borgo-Labs.
  It can be transferred later.
- A live dashboard of the gates (private to the owner): https://claude.ai/artifact/3xPcMxAzAs4ZHnBSVmvkgN
