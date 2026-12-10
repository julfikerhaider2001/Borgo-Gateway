# Bench test: ECM50-A07 gateway

Gated bench test of the Ebyte ECM50-A07 (ESP32-S3R8, MicroPython) before it goes into a project.
A gate starts only after the previous one is approved in writing (`GATE N APPROVED`).

## Setup

- Gateway on the bench PC (Windows 11) over USB-C, CH340 on **COM3**, 115200 baud, MicroPython REPL.
- Uplink is **Wi-Fi only**. Ethernet, BLE and LoRa stay off.
- Broker: public **broker.hivemq.com:1883** (no TLS, no auth). Anyone can read it, so nothing private goes over it.
- Topic root: `borgo/ecm50/14c19fc14e50/` (the gateway's `machine.unique_id()`).
- PC tools: Mosquitto CLI (`C:\Program Files\mosquitto\mosquitto_pub.exe`, `mosquitto_sub.exe`).
- Device tools, in `bench/tools/` (run from Git Bash with
  `powershell.exe -NoProfile -ExecutionPolicy Bypass -File <script> ...`):
  - `mpexec.ps1 -CodeFile <file.py>`: runs a snippet through the raw REPL and prints its output.
  - `mpput.ps1 -LocalPath <file> -RemotePath </path>`: uploads a file and checks it by SHA-256. It never
    echoes the file contents. Prefix it with `MSYS_NO_PATHCONV=1` so Git Bash does not rewrite `/path`.

## Constraints

- **No antennas are fitted.** LoRa never transmits: nothing is written to UART2 (GPIO 39/40) while M1 (GPIO 41)
  is 0. Wi-Fi runs at reduced TX power with the gateway placed next to the router.
- **No relay commands over the public broker.** Remote commands may only blink the WIFI LED (GPIO 45).
  The relays (GPIO 15/16) are not driven from MQTT during this test.
- **No secrets in the repo.** Wi-Fi credentials live in `gateway_test/secrets.py` (gitignored) and are never
  printed or logged. Commit only `secrets_example.py`.
- No firmware flashing and no change to `/boot.py` until Gate 7. Test files put on the device are deleted again.

## Gates

| Gate | Scope | Pass criteria |
|---|---|---|
| 0 Preconditions | PC tools, broker reachable, device baseline | COM3 answers with the expected firmware and unique_id; only `/boot.py`; Mosquitto CLI works; PC to HiveMQ round trip OK; `mpput` hash MATCH; this file committed, nothing pushed |
| 1 Board health | On-board only: RUN/WIFI LEDs, DI1/2, AI1/2 at 0 mA, BOOT key, RTC, heap, flash read/write | Every on-board check reads its expected value; no reset or exception during 10 min idle |
| 2 Wi-Fi uplink | Station mode at reduced TX power: DHCP, DNS, NTP, TCP to the broker | IP lease received, `broker.hivemq.com` resolves, NTP time within 2 s of the PC, TCP connect to port 1883 succeeds |
| 3 MQTT link | Connect with LWT, latency, drop and reconnect | LWT `offline` seen on an unclean drop; 20 round trips all answered, median latency recorded; reconnects within 30 s after Wi-Fi is cut |
| 4 Deploy gateway program | `gateway_test/main.py` + `secrets.py` uploaded with `mpput`, autostart | Starts by itself after a power cycle; status page on port 80 loads; every topic publishes on schedule |
| 5 Smoke test with Home Assistant | End device: ESP32 DevKit V1 with custom firmware, via HiveMQ | Gateway to HA and HA to gateway (WIFI LED blink) both work; 30 min soak with no lost messages and no reboot |
| 6 Write-up | Results, numbers, open issues | TESTING.md results complete, README updated, local commit reviewed before any push |
| 7 (later) PSRAM firmware 260717 | Flash the octal-SPIRAM image, re-run Gates 1-4 | 8 MB PSRAM visible in `gc.mem_free()`; Gates 1-4 pass again |
| 8 (later) LoRa end device | Needs antennas on both ends and an E22-400T22D | Point-to-point link at 433.125 MHz both directions; antennas fitted before any TX |

## Gate 0 results (2026-12-11)

| # | Criterion | Evidence | Result |
|---|---|---|---|
| G0.1 | COM3 answers; firmware, machine and unique_id match the baseline; only `/boot.py` | `MicroPython v1.26.0-preview.218.g2ce63b142.dirty on 2025-10-17`, `Generic ESP32S3 module with ESP32S3`, build `ESP32_GENERIC_S3`, unique_id `14c19fc14e50`, listing `file: /boot.py 139` | PASS |
| G0.2 | Mosquitto CLI installed and runnable | winget `EclipseFoundation.Mosquitto` 2.1.4 in `C:\Program Files\mosquitto`; `mosquitto_sub version 2.1.4 running on libmosquitto 2.1.0` | PASS |
| G0.3 | PC to broker.hivemq.com round trip | Published `gate0-pc-20261210T194950Z-12503` to `borgo/ecm50/14c19fc14e50/bench/pc`; subscriber (`-C 1 -W 15`) got exactly that message, both exit codes 0 | PASS |
| G0.4 | `mpput` hash MATCH, test file deleted | 3000-byte random file: `/_bench_tmp.bin size local=3000 device=3000 MATCH`; after `os.remove` the listing is `[('boot.py', 139)]` | PASS |
| G0.5 | TESTING.md written, local commit, nothing pushed, no secrets staged | This file and `bench/` committed locally; `secrets.py` not present or staged; no push | PASS |
| G0.6 | Constraint recorded: no antennas fitted | See Constraints above | PASS |

Baseline (`bench/gate0_baseline.py`, read-only):

```
uname: sysname='esp32', release='1.26.0-preview', machine='Generic ESP32S3 module with ESP32S3'
freq_hz: 160000000
mem_free: 150592 mem_alloc: 15808      (after gc.collect())
unique_id: 14c19fc14e50
reset_cause: 1 PWRON_RESET
flash_size: 16777216                   (16 MB)
statvfs: bsize 4096, 3584 blocks, 3581 free (14336 KB total, 14324 KB free)
file: /boot.py 139
```

Notes:

- `gc.mem_free()` read about 150 KB here, against about 207 KB in an earlier session and about 310 KB in the
  README. MicroPython on the ESP32 adds heap areas from the IDF heap on demand, so the figure depends on what
  has run since boot (ASSUMED). It is not a fault; Gate 1 should record the heap after a fresh reset.
- The Mosquitto installer also registered and started a local **Mosquitto Broker** Windows service
  (`mosquitto`, AUTO_START, RUNNING, listening on 127.0.0.1:1883 and [::1]:1883 only). It is not used by
  this test and was left unchanged.
