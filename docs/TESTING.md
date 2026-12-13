# Bench test: ECM50-A07 gateway

> Paths in this file follow the repo layout of 2026-12-14 (`gateway/`, `bench/gates/`, `docs/`, `vendor/`).
> Before that, the program was in `gateway_test/`, the bench scripts in `bench/`, and this file at the top level.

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
  - `mpreset.ps1`: `machine.reset()` from the raw REPL, then confirms the `>>>` prompt.
  - `mpput.ps1 -LocalPath <file> -RemotePath </path>`: uploads a file and checks it by SHA-256. It never
    echoes the file contents. Prefix it with `MSYS_NO_PATHCONV=1` so Git Bash does not rewrite `/path`.

## Constraints

- **No antennas are fitted.** LoRa never transmits: nothing is written to UART2 (GPIO 39/40) while M1 (GPIO 41)
  is 0. Wi-Fi runs at reduced TX power with the gateway placed next to the router.
- **No relay commands over the public broker.** Remote commands may only blink the WIFI LED (GPIO 45).
  The relays (GPIO 15/16) are not driven from MQTT during this test.
- **No secrets in the repo.** Wi-Fi credentials live in `gateway/secrets.py` (gitignored) and are never
  printed or logged. Commit only `secrets_example.py`.
- No firmware flashing and no change to `/boot.py` until Gate 7. Test files put on the device are deleted again.

## Gates

| Gate | Scope | Pass criteria |
|---|---|---|
| 0 Preconditions | PC tools, broker reachable, device baseline | COM3 answers with the expected firmware and unique_id; only `/boot.py`; Mosquitto CLI works; PC to HiveMQ round trip OK; `mpput` hash MATCH; this file committed, nothing pushed |
| 1 Board health | On-board only: RUN/WIFI LEDs, DI1/2, AI1/2 at 0 mA, BOOT key, RTC, heap, flash read/write | Every on-board check reads its expected value; no reset or exception during 10 min idle |
| 2 Wi-Fi uplink | Station mode at reduced TX power: DHCP, DNS, NTP, TCP to the broker | IP lease received, `broker.hivemq.com` resolves, NTP time within 2 s of the PC, TCP connect to port 1883 succeeds |
| 3 MQTT link | Connect with LWT, latency, drop and reconnect | LWT `offline` seen on an unclean drop; 20 round trips all answered, median latency recorded; reconnects within 30 s after Wi-Fi is cut |
| 4 Deploy gateway program | `gateway/main.py` + `secrets.py` uploaded with `mpput`, autostart | Starts by itself after a power cycle; status page on port 80 loads; every topic publishes on schedule |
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

Baseline (`bench/gates/gate0_baseline.py`, read-only):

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

## Gate 1 results (2026-12-11)

Board-side scripts: `bench/gates/gate1_a_identity.py` ... `bench/gates/gate1_i_leds.py`, run in order with `mpexec.ps1`
straight after `mpreset.ps1`. Wi-Fi never connected (scan only, 8 dBm), BLE scan passive only, LoRa
touched only in config mode (M1 = 1), relays not driven, nothing flashed, `/boot.py` unchanged.

| # | Criterion | Evidence | Result |
|---|---|---|---|
| G1.1 | Fresh reset + identity | `rst:0xc (RTC_SW_CPU_RST)`, `reset_cause: 2 HARD_RESET`, `MicroPython v1.26.0-preview.218.g2ce63b142.dirty on 2025-10-17`, `ESP32_GENERIC_S3`, unique_id `14c19fc14e50`, 160 MHz, HEAP_START 209056 (mem_alloc 2400) | PASS |
| G1.2 | Flash 64 KB write/read hash match, file deleted | 65536 B written and read, sha256 `b20f4a52...6f0355` both sides, `HASH MATCH`; write 1351 ms = 47.4 KB/s, read 49.5 ms = 1292 KB/s; listing afterwards `['boot.py']` | PASS |
| G1.3 | RTC +2 s ±1, temperature 20-70 °C | RTC set `(2026,12,11,4,12,0,0,0)`, after 2 s `rtc_delta_s: 2.000`, `ticks_ms_delta: 2000`; `mcu_temperature_C: 29` | PASS |
| G1.4 | LoRa registers = factory, AUX high | M1 0 -> 1, `C1 00 09` written in config mode only, reply `c10009000000620017030000` = expected; M1 back to 0, `AUX_after: 1` | PASS |
| G1.5 | W5500 initialises without error | `constructor: OK`, `active: True`, `status: 1` (ETH_STARTED, no link; ASSUMED from MicroPython's LAN status enum), `isconnected: False`, MAC `14:c1:9f:c1:4e:53` (ESP base MAC + 3), `active_after: False` | PASS |
| G1.6 | Wi-Fi scan finds ≥1 AP at txpower 8 | `txpower_dBm: 8.0`, 3 APs: `AP1` ch 3 -73 dBm, `AP2` ch 3 -92, `AP3` ch 2 -94 (names hidden); radio off afterwards. Later scans found 3-5 APs | PASS |
| G1.7 | BLE passive scan starts and stops cleanly | `ble_active: True`, `scan_done_event: True`, `ble_active_after: False`; 13 advertisements from 2 unique addresses (later runs 15-19 from 3) | PASS |
| G1.8 | No growth of free memory over repeated radio on/off cycles (drivers claim their memory once per boot). Revised criterion, accepted by the user on 2026-12-11; original "heap within 5 %" read -25.3 % (HEAP_END 156224 vs HEAP_START 209056) | Two further Wi-Fi + BLE cycles after the first stayed flat at 124064-124256 B; mem_alloc stayed about 5.3-5.6 KB | PASS |
| G1.9 | LEDs: RUN steady, WIFI blinking 1 Hz | `RUN_gpio21: 1`, GPIO45 sampled every 250 ms `[0,0,1,1,0,0]`, Timer(0) left running; user visual check 2026-12-11: "run led is on, wifi led blinking" | PASS |

Notes:

- **G1.8 is a driver memory cost, not a leak.** On this build `gc.mem_free()` = free space in the 64000-byte
  GC area + the largest block the IDF heap could still add ("max new split" in `micropython.mem_info()`).
  The Python side stayed small (mem_alloc 2400 -> about 6000 B, mostly the test scripts' globals). The
  drop comes from the network drivers taking IDF heap the first time they start, and they keep it after
  `active(False)`. Attribution run after a second reset: flash -0.5 %, RTC -0.8 %, W5500 -8.7 %,
  Wi-Fi -24.7 %, BLE -40.6 % (cumulative). Two more Wi-Fi + BLE cycles left it flat (124064-124256 B), so
  the cost is paid once per boot and doesn't grow per cycle. The original 5 % criterion only made sense if no
  radio driver started between the two readings, so it was replaced by the revised G1.8 above.
  Keep the 8 MB PSRAM firmware (Gate 7) in mind if heap gets tight.
- **G1.9 timing:** the user's confirmation was relayed before the step-9 script had run in this session
  (the board had been reset twice since earlier LED use). The LED state above was measured after the script
  ran and matches what the user described.
- **Wi-Fi margin for Gate 2:** the strongest AP was -73 dBm at 8 dBm TX with no antenna. The user chose to keep
  the board where it is for Gate 2.
- `secrets_example.py` had been renamed to `secrets.py` during Gate 1. It was restored afterwards with
  `git checkout gateway/secrets_example.py`. The user's `gateway/secrets.py` exists alongside it and
  is gitignored; it is never read or printed during the tests.

## Gate 2 results (2026-12-11)

Board-side scripts: `bench/gates/gate2_a_connect.py` ... `bench/gates/gate2_f_off.py`, plus `bench/gates/gate2_diag_scan.py`.
`secrets.py` was uploaded with `mpput.ps1` and stays on the device for Gate 4. No script prints the SSID or
password; the configured network is not named here.

| # | Criterion | Evidence | Result |
|---|---|---|---|
| G2.1 | secrets.py uploaded with hash MATCH, no secret printed | `/secrets.py size local=415 device=415 MATCH`; scripts print only connected / not connected and status codes | PASS |
| G2.2 | DHCP IP within 20 s at txpower ≤ 13 dBm | After a fresh reset: `txpower 8.00 dBm: not connected after 20025 ms, status 1001`, same at 11.00 and 13.00 dBm; Wi-Fi turned off. No higher power tried | FAIL |
| G2.3 | broker.hivemq.com resolves | Needs an IP | NOT RUN |
| G2.4 | NTP sets the clock, year 2026 | Needs an IP | NOT RUN |
| G2.5 | TCP to broker:1883 connects 5/5 | Needs an IP | NOT RUN |
| G2.6 | 0 drops in 120 s | Needs an IP | NOT RUN |

Diagnostic after the failure (8 dBm scan, compared on the device; the SSID is not printed), run twice:
`ssid_is_placeholder: False pass_is_placeholder: False`, `target_visible: True`,
`target: ch=3 rssi=-74 authmode=3` and `rssi=-75` (authmode 3 = WPA2-PSK).

Notes:

- The gateway hears the configured access point at -74/-75 dBm but never completes the connection. Status
  1001 (CONNECTING) for the whole 20 s at every power level. With MicroPython's default of unlimited
  reconnects, `status()` keeps reporting CONNECTING and hides the disconnect reason (ASSUMED from the ESP32
  port's `network_wlan.c`).
- Likely causes, not yet separated: (a) uplink too weak: without an antenna, 8-13 dBm from the gateway may not
  reach the AP even though the AP's signal reaches the gateway; (b) a wrong password (only the user can check
  `secrets.py`); (c) an AP-side restriction such as MAC filtering or WPA3-only / PMF settings.
- Next diagnostic (needs approval): one connect at 8 dBm with `wlan.config(reconnects=2)` so that `status()`
  returns the reason code: 200 beacon timeout, 201 no AP found, 202 wrong password, 203 association failed,
  204 handshake timeout (MicroPython constants, ASSUMED). 202 or 204 at -74 dBm points to the password; 200 or
  203 points to the radio link. Other ways forward: fit the Wi-Fi antenna, move the board closer to the router,
  or test with a phone hotspot next to the board.
- Device state after Gate 2: Wi-Fi inactive, files `/boot.py` (139 B) and `/secrets.py` (415 B).

## Gate 2 re-run (2026-12-14): PASS

What changed: the kit's Wi-Fi antenna (Ebyte TXWF-XPL-150, 2.4/5.8 GHz, SMA male) is now on the **Wi-Fi ANT**
port, and the 433 MHz whip (6 dBi) on the **4G/LoRa ANT** port. The USB port changed: the gateway is now **COM4**
and the blue USB-RS485 stick is **COM5** (both CH340; told apart by the `>>>` prompt). Same scripts, same network,
same `secrets.py`, run straight after `mpreset.ps1`. LoRa not touched.

| # | Criterion | Evidence | Result |
|---|---|---|---|
| G2.2 | DHCP IP within 20 s at txpower ≤ 13 dBm | `txpower 8.00 dBm: connected, IP after 3210 ms`; lease on a private /24, `rssi_dBm: -53`, `status: 1010` | PASS |
| G2.3 | broker.hivemq.com resolves | `dns_ms: 39`, one address returned | PASS |
| G2.4 | NTP sets the clock, year 2026, within 2 s of the PC | `ntp attempt 1: OK in 57 ms`; then `dev_utc 19:48:07` read between PC `19:48:07.66` and `19:48:08.43` (UTC) | PASS |
| G2.5 | TCP to broker:1883 connects 5/5 | `tcp_ok: 5/5 median_ms: 287` (211-316 ms) | PASS |
| G2.6 | 0 drops in 120 s | `samples: 25 connected: 25 drops: 0`, RSSI min -54 / median -53 / max -49 dBm | PASS |
| G2.7 | Wi-Fi off afterwards, files unchanged | `wlan_active: False`, listing `boot.py 139`, `secrets.py 415` | PASS |

Notes:

- **Cause of the first failure, now PROVEN:** no Wi-Fi antenna. With the antenna the AP reads -53 dBm instead of
  -74 dBm (about 21 dB better) and the board joins at the lowest power step, 8 dBm. The password and router were fine.
- Shoummo bhai's earlier notes on the same model show the same failure and the same fix.

## Gate 3 results (2026-12-14): PASS

Run on 14 Dec 2026, 01:57:13-02:00:21 Dhaka (19:57-20:00 UTC on 13 Dec), about 3 min on the gateway.
Gateway on COM4 after `mpreset.ps1`; `bench/gates/gate3_pc.sh` ran `bench/gates/gate3_a_session.py` (umqtt.simple, built into
the firmware) and drove the PC side with Mosquitto 2.1.4. Broker `broker.hivemq.com:1883`, keepalive 60 s, last
will `offline` (QoS 1) on `borgo/ecm50/14c19fc14e50/status`. Wi-Fi at 8 dBm. No relays, no LoRa. PC receive times come
from bash `$EPOCHREALTIME`, because mosquitto_sub's `%U` format is not supported on Windows.

| # | Criterion | Evidence (times are Dhaka) | Result |
|---|---|---|---|
| G3.1 | Connect with last will, `online` seen by the PC | `G3.1 wifi_ms: 2364 txpower: 8.0 rssi: -53 mqtt_online_ms: 5217`; PC saw `status online` at 01:57:16 | PASS |
| G3.2 | 20 round trips PC → gateway → PC, all answered, median recorded | `G3.2 echoed: 20`, PC got 20/20 pongs 01:57:19-01:57:47. RTT median 850 ms, min 699, max 3255 (ping 1, which includes the PC publisher's connect); pings 3-20: median 842 ms, max 1051 ms | PASS |
| G3.3 | Last will on an unclean drop within about 90 s | `bench/cut` at 01:58:17, radio off with no DISCONNECT; `status offline` at 01:59:47 = **90.0 s** later (1.5 × keepalive) | PASS |
| G3.4 | Reconnects by itself within 30 s | Radio on after 120 s; `G3.4 wifi_ms: 1827 mqtt_online_ms: 3297 rssi: -54`; PC saw `online` at 02:00:20 | PASS |

Baseline for comparison: PC → broker → PC alone measured 226-373 ms (persistent publisher), so the gateway leg adds
about 0.5 s. ASSUMED: most of that is the round trip to the broker's Frankfurt address (52.28.90.239) and Wi-Fi power save.

Notes:

- **Script bug found and fixed (not a gateway fault):** the run ended with `client.disconnect()` followed at once by
  `wlan.active(False)`, so the DISCONNECT never left the board and the broker posted a stray `offline` at 02:01:50,
  90 s later. The script now waits 1.5 s before turning the radio off. The Gate 4 program needs the same wait.
- The PC script waited for the subscriber's 330 s `-W` limit after the test had finished, which looked like a hang and
  was interrupted by the user; all results were already logged. It now stops the subscriber 3 s after the gateway finishes.
- Device state after Gate 3: Wi-Fi inactive, files `/boot.py` and `/secrets.py` only (the script runs from RAM).

## Gate 4 results (2026-12-14): PASS

Run on 14 Dec 2026, 02:08-02:17 Dhaka. Before upload, `gateway/main.py` was made bench-safe:

- Settings now come from a new non-secret `gateway/config.py` first, then `secrets.py`. The board's
  `secrets.py` says `UPLINK = 'eth'`; `config.py` sets `UPLINK = 'wifi'`, `WIFI_TXPOWER = 8`, `PERIOD_S = 5`,
  `ALLOW_REMOTE_OUTPUTS = False`. `secrets.py` was not read or changed (only its non-secret fields were listed).
- With `ALLOW_REMOTE_OUTPUTS = False`, MQTT `do1/set`, `do2/set`, `lora/send`, `rs485/send` and the web page's relay
  POSTs are refused. New safe command `led/set`: blinks the WIFI LED 3 times and echoes the payload to `led/ack`.
- Wi-Fi TX power is set from config (was the driver default, about 20 dBm).
- `mpexec.ps1` and `mpput.ps1` now send Ctrl-C twice first, so they still work while `main.py` runs.
  New `bench/tools/mplisten.ps1` records the serial log with PC timestamps (optionally after a reset).

`/config.py` (460 B) and `/main.py` (10205 B) uploaded with `mpput.ps1`, both `MATCH`; `compile()` on the board OK.
Then `bench/gates/gate4_pc.sh` (reset with serial capture, broker log, page fetch, command checks), then a manual power cycle.

| # | Criterion | Evidence (Dhaka time) | Result |
|---|---|---|---|
| G4.1 | Starts by itself after a reset and after a power cycle | Reset 02:08:14.9: `ECM50 gateway test ... uplink wifi remote outputs False` 02:08:15.4, `Network up` 02:08:17.7, `MQTT connected` 02:08:21.4. Power cycle by the user: last `io` before the gap 02:14:52, broker `offline` (last will) 02:16:22 (+90 s), `online` 02:16:26 by itself; `/api` `uptime_s: 72` at about 02:17:38, so about 6 s from power-on to online | PASS |
| G4.2 | Status page on port 80 loads | `GET /` 200, 1330 B, 0.31 s; `GET /api` 200 in 0.86 s, `{"ip": "192.168.1.110", "uplink": "wifi", "mqtt": true, "do": [0, 0], ...}`; `/api` 200 again after the power cycle | PASS |
| G4.3 | Every topic publishes on schedule | 20 `io` messages from 02:08:21 to 02:09:58, intervals 4.79-5.26 s (set to 5 s); `status online` retained; `io` resumed at 02:16:26 after the power cycle | PASS |
| G4.4 | No errors in the serial log | 100 s boot log after the reset: the program printed no errors. The firmware prints `E (301) quad_psram: PSRAM ID read error ...` and `E (302) esp_psram: PSRAM enabled but initialization failed` at every boot (known, see Gate 7). Not re-read after the power cycle because the USB cable was then not connected to the PC | PASS |
| G4.5 | Remote outputs locked | `POST /do1/1` → `{"error": "relays disabled (ALLOW_REMOTE_OUTPUTS = False)"}`; MQTT `do1/set 1` → serial `ignored (remote outputs disabled): do1/set`; `io` kept `"do": [0, 0]` | PASS |
| G4.6 | LED command acknowledged | `led/set` → `led/ack` 1.6 s after the broker relayed it (0.9 s of that is the blink); after the power cycle 3 more at 02:17:12, 02:17:20, 02:17:27. Blink seen by the user (confirmed 2026-12-14) | PASS |

Notes:

- AI1/AI2 read 0.00 mA and DI1/DI2 read 0, as expected with nothing wired.
- The last will after the power cut arrived 90 s after the last packet, the same as Gate 3.
- After the power cycle Windows listed no COM ports: the gateway's USB (and the RS485 stick) were not connected to the
  PC. The gateway ran from its other supply or a charger; reconnect USB to use the bench tools again.
- Board state after Gate 4: `/boot.py`, `/secrets.py`, `/config.py`, `/main.py`; `main.py` runs at every boot.
  To stop it, the tools send Ctrl-C; to remove it, delete `/main.py`.

## Gate 5 results (2026-12-14): G5.1-G5.3 PASS, G5.4 soak DEFERRED

End device: ESP32 DevKit V1 (ESP32-WROOM-32, CP210x on COM8), firmware `end_device/` (PlatformIO, espressif32 7.0.1,
Arduino core 2.0.17, PubSubClient 2.8.0; RAM 14.0 % / flash 59.3 %). Device id `b4ebcd`, topics under
`borgo/enddev/b4ebcd`. Wi-Fi credentials in the gitignored `end_device/include/secrets.h`, created by the owner.
Flashed by Claude on the owner's yes. Every 10 s it publishes `ed b4ebcd <seq>` to the gateway's `led/set`
(the gateway's only allowed remote command), times the `led/ack`, counts the gateway's `io`, and reports every 60 s.
The gateway now on COM4 (blue RS485 stick unplugged); `gateway/main.py` updated first so `led/ack` is sent
on receipt, before the 0.9 s blink, and `io` carries `mem_free`.

| # | Criterion | Evidence (Dhaka time) | Result |
|---|---|---|---|
| G5.1 | End device → gateway, 10/10 | Run 1 (fw 1.0.0) 02:40:36-02:42:46: 14/14 acked. Run 2 (fw 1.0.1) 02:44:37-02:46:45: 13/13 acked; report `"sent":12,"acks":11,"unanswered":0,"lost":0` with the 12th acked the same second | PASS |
| G5.2 | Gateway → end device, 10/10 | Run 2 report 02:46:35: `"io_rx":23,"io_gaps":0` in 120 s (5 s period), plus every `led/ack` | PASS |
| G5.3 | Delay under 2 s (95th percentile) | Run 1 first 10 round trips 725-937 ms; run 2 `"rtt_avg_ms":809,"rtt_max_ms":1033`; all under 2 s | PASS |
| G5.4 | 30 min soak: 0 reconnects, memory steady | Deferred by the owner on 2026-12-14 (option 3), to be run later as a longer soak. Seen in 2 min: `"mqtt_connects":1,"wifi_drops":0`, end-device heap 251.8 KB steady | DEFERRED |

Notes:

- **End-device bug found and fixed:** firmware 1.0.0 dropped any payload of 80 characters or more, and the gateway's
  `io` (about 95 characters once `mem_free` was added) was silently dropped, so run 1 showed `"io_rx":0`. 1.0.1 uses a
  256-byte buffer; the 512-byte MQTT buffer still caps the size.
- **DevKit power:** on the first boots the DevKit's USB port disappeared about 0.5 s after the program started Wi-Fi,
  twice (`rst:0x1 POWERON_RESET`, then "port closed"). ASSUMED power sag at Wi-Fi start. Fixed by the owner
  plugging it straight into the laptop.
- Gateway `mem_free` in `io` saw-tooths from about 136 KB down to about 95 KB, then recovers after garbage collection
  (02:46:19 → 02:46:24). Normal for MicroPython; the soak must show the high point stays level.
- AI1/AI2 read 0.03 and 0.54 mA once each with nothing wired (02:44:33, 02:46:34). ASSUMED floating-input noise.
- The DevKit keeps sending a command every 10 s while it is powered, so the gateway's WIFI LED keeps blinking.
