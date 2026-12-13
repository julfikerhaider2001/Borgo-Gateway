# Handoff: ECM50-A07 gateway bench test

State on 2026-12-14. For whoever picks up the bench test next (a person or a Claude session).
Read `README.md` (board, pin map, firmware) and `docs/TESTING.md` (gate plan, criteria, results) as well.

## Where it stands

| Gate | Result | Commit |
|---|---|---|
| 0 Preconditions | PASS | `4ad5b53` |
| 1 Board health (on-board only) | PASS (G1.8 criterion revised and accepted by the owner) | `1510782` |
| 2 Wi-Fi uplink | PASS on re-run 2026-12-14 with the Wi-Fi antenna fitted (first run FAIL, `90a9579`) | `a70ede1` |
| 3 MQTT link | PASS 2026-12-14 (online 5.2 s, 20/20 round trips median 0.85 s, last will 90 s, reconnect 3.3 s) | `354241c` |
| 4 Deploy program | PASS 2026-12-14 (autostart after reset and power cycle, page, io every 5 s, remote outputs locked) | `b5fa938` |
| 5 Smoke test with end device | G5.1-G5.3 PASS 2026-12-14 (both ways through HiveMQ, round trip about 0.8 s); G5.4 30 min soak deferred by the owner | this commit |
| 6 Write-up | not started | |
| 7 PSRAM firmware, 8 LoRa end device | later | |

Do not start a gate until the owner writes `GATE N APPROVED` for the previous one.

**Gate 2 solved (2026-12-14).** The first run failed only because no Wi-Fi antenna was fitted. With the
kit's TXWF-XPL-150 on the Wi-Fi ANT port, the gateway joins at 8 dBm in 3.2 s at -53 dBm, and DNS, NTP,
TCP and the 120 s stability check all pass. Details are in `docs/TESTING.md`.

## Board state now

- Firmware: Ebyte `ECM50_firmware_251017` (MicroPython v1.26.0-preview). Unchanged, never reflashed.
- Files on the board: `/boot.py` (factory, untouched), `/secrets.py` (credentials; its `UPLINK = 'eth'` is
  overridden), `/config.py` (non-secret: Wi-Fi uplink, 8 dBm, remote outputs off) and `/main.py`.
- **`main.py` runs at every boot**: Wi-Fi on, MQTT to HiveMQ, status page on port 80, `io` every 5 s. LoRa is only
  read (M1 = 0, nothing written). BLE and Ethernet off. The relays have never been driven; remote outputs are off.
- The bench tools send Ctrl-C first, which stops `main.py` until the next reset.

## Safety rules

- Antennas fitted since 2026-12-14: Wi-Fi ANT = TXWF-XPL-150 (2.4/5.8 GHz), 4G/LoRa ANT = 433 MHz whip,
  6 dBi. Never transmit on either radio with its antenna off.
- Still no LoRa transmission until Gate 8 is approved: write to UART2 only while M1 (GPIO41) = 1, which is
  config mode and never transmits. Gate 8 also needs a 433 MHz end device. The E810-Z01M converter and the
  USB-RS485 stick in the kit are not radios.
- Wi-Fi transmit power stays at 13 dBm or below. BLE scans are passive only.
- On the public broker `broker.hivemq.com`, relay commands stay off: remote commands only blink the WIFI LED.
- Never read or print `gateway/secrets.py`, and never commit Wi-Fi names or passwords. Upload it
  only with `mpput.ps1`.
- Report before every `git push` and wait for the owner's go-ahead.

## How to work on the bench (Windows PC ALIFS_PC)

- The gateway is on **COM4** (CH340), 115200 baud, since 2026-12-14 (was COM3). The USB-RS485 stick is COM5. Pass `-Port COM4` to the tools.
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

- Gate 2 is solved: the missing Wi-Fi antenna was the cause. Gates 3 and 4 passed; Gate 5 passed except the soak, which the owner deferred. Next: the long soak (e.g. overnight), then Gate 6.
- Gate 1 results in `docs/TESTING.md` list nearby network names. Hiding them was proposed and not yet decided.
- A second unmarked mag-base whip in the kit has an unknown band (433 MHz or 4G): read its label before
  using it on an end device.
- Gate 5 end device: an ESP32 DevKit V1 from the owner's Home Assistant nodes, with custom firmware
  that talks to HiveMQ directly.
- Whether 433 MHz at 22 dBm is allowed under BTRC rules: UNKNOWN. Check before any field use.
- This repo is on the owner's personal GitHub, because their account can't create repos in Borgo-Labs.
  It can be transferred later.
- A live dashboard of the gates (private to the owner): https://claude.ai/artifact/3xPcMxAzAs4ZHnBSVmvkgN
