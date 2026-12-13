# Borgo gateway: Ebyte ECM50-A07

An industrial ESP32-S3R8 controller with RS485, LoRa (E22-400T22D, 410-493 MHz), Ethernet (W5500), Wi-Fi/BLE,
2 DI, 2 AI (4-20 mA), 2 relays and an 8-28 V supply. It runs MicroPython.
It is **not** a LoRaWAN gateway: the LoRa radio is Ebyte's own point-to-point protocol, so it only talks to other E22 modules.

## Layout

```
gateway/              Program that runs on the ECM50 (MicroPython): every port to MQTT, status page on port 80
  main.py               autostarts on the board
  config.py             non-secret settings (uplink, Wi-Fi TX power, remote outputs on/off), read first
  secrets_example.py    copy to secrets.py (gitignored) for Wi-Fi and MQTT credentials
end_device/           ESP32 DevKit test end device (PlatformIO, Arduino); copy include/secrets.example.h to secrets.h
bench/
  gates/                one script per bench-test step (gate0_... to gate4_...), plus the PC-side drivers
  tools/                mpexec / mpput / mpreset / mplisten: talk to the board's MicroPython over USB serial
docs/
  TESTING.md            bench-test plan and full results, gate by gate
  report/               test report PDF (and the script that builds it)
  photos/               photos of the kit
vendor/ebyte-ecm50-a/ Ebyte's manuals, pin list, sample scripts and firmware images
external/             third-party material, gitignored (Shoummo bhai's earlier project archive)
HANDOFF.md            where the bench test stands and how to carry on
```

| Vendor file | What |
|---|---|
| `vendor/ebyte-ecm50-a/ECM50-A_User_Guide_EN_V1.1.pdf` | Ebyte software guide: Thonny, flashing, one test per port |
| `vendor/ebyte-ecm50-a/ECM50-A_ProductManual_EN_V1.0.pdf` | Specs, wiring, what the LEDs mean |
| `vendor/ebyte-ecm50-a/ECM50-A_Pin_List_V1.0.xlsx` | GPIO map |
| `vendor/ebyte-ecm50-a/E22-xxxT22D-V2.2_UserManual_CN_V1.2.pdf` | LoRa module manual (Chinese): modes and registers |
| `vendor/ebyte-ecm50-a/samples/` | Ebyte's sample scripts (see the known bugs below) |
| `vendor/ebyte-ecm50-a/firmware/` | Ebyte MicroPython images `251017` (factory) and `260717` (octal PSRAM) |

Source: Ebyte's public Drive folder (linked from the CNX Software article)
https://drive.google.com/drive/folders/1re8_s5b_aYJRX2JCocJvN8VO6b9KduVX, and https://www.cdebyte.com/products/ECM50-A07.

## Pin map (ECM50-A_Pin_List_V1.0)

| Function | GPIO |
|---|---|
| RS485 (UART1) | TX 17, RX 18. No DE pin: direction switches automatically |
| LoRa E22-400T22D (UART2, 9600 8N1) | TX 39, RX 40, M1 41 (0 normal / 1 config, M0 tied low), AUX 42 |
| Ethernet W5500 (SPI1) | SCK 12, MOSI 11, MISO 13, CS 47, INT 14, RST 48 |
| DI1 / DI2 | 4 / 5 (NPN by default) |
| DO1 / DO2 (relays, 3 A 250 VAC, SPDT) | 15 / 16 |
| AI1 / AI2 (4-20 mA) | 6 / 7, ADC with 11 dB attenuation, 150 ohm shunt: mA = uV / 150000 |
| LED RUN / LED WIFI | 21 / 45 (the ETH, LoRa and PWR LEDs are driven by hardware) |
| TF card (SPI2) | CS 1, SCK 10, MISO 9, MOSI 46, CD 3 |
| Debug UART0 (USB-C, CH340) | TX 43, RX 44, 115200 baud |
| BOOT key | 0 |

Strapping pins 0, 3, 45 and 46 are already used: don't add hardware to them.

## As delivered (read over USB on 2026-12-11)

- Firmware `ECM50_firmware_251017` = MicroPython v1.26.0-preview, generic ESP32-S3 build. Only the default `boot.py`.
- PSRAM **not detected** by this build: about 310 KB of heap. `260717` (MicroPython v1.29.0-preview,
  "Octal-SPIRAM") should enable the 8 MB.
- LoRa registers (`C1 00 09` in config mode): address 0x0000, NETID 0, 9600 8N1, air rate 2.4 kbps, 22 dBm,
  channel 23 = **433.125 MHz**, transparent mode, no encryption key. These are Ebyte's factory defaults.

## Flashing firmware (Ebyte user guide section 2.4)

Use `flash_download_tool_3.9.5` (Ebyte Drive `04_Tools`), chip ESP32-S3, image at 0x0, baud 1152000, then press
Reset. This replaces everything on the flash, including any files you uploaded, so back up `main.py` and
`secrets.py` first.

## Known bugs in Ebyte's samples

- `AI.py` prints `val_raw2`, which it never defines, so it crashes at AI2.
- `eth.py` sets the same fixed MAC on every unit, so two gateways on one network would clash. Leave the MAC alone.
  It also closes an undefined `client_socket`.
- Comments name the wrong pins (AI "gpio1/gpio11", LED "GPIO 39"). The code and the pin list are right.
