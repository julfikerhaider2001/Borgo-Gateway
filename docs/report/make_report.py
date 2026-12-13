"""Build the ECM50-A07 bench-test report PDF.

Run from the repo root:  uv run --with reportlab python docs/report/make_report.py
Output: docs/report/ECM50-A07_bench_test_report.pdf
Source of every number: docs/TESTING.md (results) and HANDOFF.md (state). No credentials or network names.
"""
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle)

OUT = Path(__file__).with_name("ECM50-A07_bench_test_report.pdf")

INK = colors.HexColor("#1d1d1f")
MUTED = colors.HexColor("#6e6e73")
RULE = colors.HexColor("#d2d2d7")
FILL = colors.HexColor("#f5f5f7")
STATUS = {
    "PASS": (colors.HexColor("#e3f5e8"), colors.HexColor("#1b7a3a")),
    "PARTIAL": (colors.HexColor("#fff4db"), colors.HexColor("#8a5a00")),
    "DEFERRED": (colors.HexColor("#fff4db"), colors.HexColor("#8a5a00")),
    "NOT STARTED": (colors.HexColor("#f0f0f2"), colors.HexColor("#6e6e73")),
    "BLOCKED": (colors.HexColor("#fde8e8"), colors.HexColor("#a51d1d")),
}

base = dict(fontName="Helvetica", textColor=INK, alignment=TA_LEFT)
S = {
    "title": ParagraphStyle("title", **{**base, "fontName": "Helvetica-Bold"}, fontSize=21, leading=25),
    "sub": ParagraphStyle("sub", **{**base, "textColor": MUTED}, fontSize=10.5, leading=14),
    "h1": ParagraphStyle("h1", **{**base, "fontName": "Helvetica-Bold"}, fontSize=13.5, leading=17,
                         spaceBefore=12, spaceAfter=5),
    "h2": ParagraphStyle("h2", **{**base, "fontName": "Helvetica-Bold"}, fontSize=10.5, leading=14,
                         spaceBefore=8, spaceAfter=3),
    "body": ParagraphStyle("body", **base, fontSize=9.5, leading=13.2, spaceAfter=4),
    "bullet": ParagraphStyle("bullet", **base, fontSize=9.5, leading=13.2, leftIndent=11, bulletIndent=1,
                             spaceAfter=2.5),
    "cell": ParagraphStyle("cell", **base, fontSize=8.6, leading=11.2),
    "cellb": ParagraphStyle("cellb", **{**base, "fontName": "Helvetica-Bold"}, fontSize=8.6, leading=11.2),
    "head": ParagraphStyle("head", **{**base, "fontName": "Helvetica-Bold", "textColor": MUTED},
                           fontSize=8, leading=10.5),
    "small": ParagraphStyle("small", **{**base, "textColor": MUTED}, fontSize=8, leading=10.5),
}


def P(text, style="body"):
    return Paragraph(text, S[style])


def bullets(items):
    return [Paragraph(t, S["bullet"], bulletText="•") for t in items]


def table(rows, widths, status_col=None, header=True):
    data = []
    for r, row in enumerate(rows):
        cells = []
        for c, v in enumerate(row):
            if header and r == 0:
                cells.append(P(v, "head"))
            elif c == status_col:
                cells.append(P("<b>%s</b>" % v, "cell"))
            else:
                cells.append(P(v, "cellb" if c == 0 else "cell"))
        data.append(cells)
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    st = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 0), (-1, -1), 0.4, RULE),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]
    if header:
        st += [("BACKGROUND", (0, 0), (-1, 0), FILL), ("LINEBELOW", (0, 0), (-1, 0), 0.8, MUTED)]
    if status_col is not None:
        for r, row in enumerate(rows):
            if header and r == 0:
                continue
            key = row[status_col].split()[0] if row[status_col] not in STATUS else row[status_col]
            key = row[status_col] if row[status_col] in STATUS else key
            if key in STATUS:
                bg, fg = STATUS[key]
                st += [("BACKGROUND", (status_col, r), (status_col, r), bg),
                       ("TEXTCOLOR", (status_col, r), (status_col, r), fg)]
    t.setStyle(TableStyle(st))
    return t


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(MUTED)
    canvas.drawString(18 * mm, 10 * mm, "Borgo Labs  |  ECM50-A07 gateway bench test report  |  14 Dec 2026")
    canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, "Page %d" % doc.page)
    canvas.restoreState()


W = A4[0] - 36 * mm
story = []

# ---------------------------------------------------------------- title
story += [
    P("ECM50-A07 gateway: bench test report", "title"),
    Spacer(1, 4),
    P("Ebyte ECM50-A07 (ESP32-S3R8, RS485 + 433 MHz LoRa, MicroPython)  |  Borgo Labs  |  "
      "Tests run 11 and 14 Dec 2026 (Dhaka time)  |  Prepared by Alif for Shoummo bhai", "sub"),
    Spacer(1, 10),
]

# ---------------------------------------------------------------- summary
story += [
    P("Summary", "h1"),
    P("The gateway works as a Wi-Fi-to-MQTT gateway on the bench. It joins Wi-Fi, talks to an MQTT broker, "
      "reports its I/O every 5 s, posts an <i>offline</i> message when it drops, reconnects on its own, starts "
      "its program after a power cut, and exchanges commands both ways with an ESP32 end device in about "
      "0.8 s. The earlier Wi-Fi failure was only the missing antenna, exactly as your notes found. "
      "Still open: a long soak run, the RS485 port, the 8 MB PSRAM firmware, and the LoRa link, which "
      "needs a 433 MHz end device we don't have yet."),
    Spacer(1, 4),
    table([
        ["Gate", "What was tested", "Result", "Key numbers"],
        ["0 Preconditions", "PC tools, broker reachable, board identity, file upload", "PASS",
         "Factory firmware 251017 (MicroPython 1.26.0-preview), 16 MB flash"],
        ["1 Board health", "Flash, clock, LoRa registers, W5500, Wi-Fi and BLE radios, memory, LEDs", "PASS",
         "Flash write 47 KB/s, read 1.3 MB/s; LoRa module on factory settings"],
        ["2 Wi-Fi uplink", "DHCP, DNS, NTP, TCP to broker, 120 s stability", "PASS",
         "Failed on 11 Dec with no antenna; passed 14 Dec with it: IP in 3.2 s at 8 dBm, -53 dBm, 0 drops"],
        ["3 MQTT link", "Connect with last will, 20 round trips, unclean drop, reconnect", "PASS",
         "Round trip median 0.85 s; offline notice after 90.0 s; reconnect in 3.3 s"],
        ["4 Program on the board", "main.py autostarts, status page, topics on time, outputs locked", "PASS",
         "Online 6 s after power-on; io every 4.8-5.3 s; page loads in 0.31 s"],
        ["5 End device via MQTT", "ESP32 DevKit to gateway and back, delay, 30 min soak", "PARTIAL",
         "Both directions 100 %; round trip avg 0.81 s, max 1.03 s; soak deferred"],
        ["6 Write-up", "This report and the repo", "PARTIAL",
         "Report done; docs/TESTING.md holds every raw result; repo push pending"],
        ["7 PSRAM firmware", "Flash Ebyte 260717 (octal PSRAM) and re-test", "NOT STARTED", "Planned"],
        ["8 LoRa end device", "433 MHz point-to-point link both ways", "BLOCKED",
         "Needs an E22-400T22D or EWD95M-400SL22 end device"],
        ["RS485 port", "Echo test with a USB-RS485 stick", "NOT STARTED", "Wiring ready"],
    ], [30 * mm, 55 * mm, 22 * mm, W - 107 * mm], status_col=2),
]

# ---------------------------------------------------------------- setup
story += [
    P("Test setup", "h1"),
    *bullets([
        "<b>Gateway:</b> ECM50-A07, factory firmware ECM50_firmware_251017 (MicroPython v1.26.0-preview), never "
        "reflashed. Powered and programmed over USB-C (CH340 serial, 115200 baud).",
        "<b>Antennas (fitted 14 Dec):</b> Ebyte TXWF-XPL-150 (2.4/5.8 GHz) on <i>Wi-Fi ANT</i>; 433 MHz 6 dBi "
        "magnetic whip on <i>4G/LoRa ANT</i>. Facing the label: Wi-Fi port on the left, LoRa on the right.",
        "<b>Uplink:</b> Wi-Fi only, transmit power held at 8 dBm (rule: 13 dBm or less on the bench). "
        "Ethernet, BLE and LoRa transmit off.",
        "<b>Broker:</b> public broker.hivemq.com:1883 (no TLS, no login). Bench only: nothing private is sent, "
        "and remote relay, LoRa and RS485 commands are disabled in the program.",
        "<b>End device:</b> ESP32 DevKit V1 (ESP32-WROOM-32), our firmware in <i>end_device/</i> "
        "(PlatformIO, PubSubClient 2.8).",
        "<b>PC tools:</b> Mosquitto 2.1.4 CLI, PowerShell raw-REPL tools in <i>bench/tools/</i>, one script per "
        "test step in <i>bench/gates/</i>. Each gate started only after written approval of the previous one.",
    ]),
]

# ---------------------------------------------------------------- details
story += [P("Results in detail", "h1")]
story += [KeepTogether([
    P("Gate 2: Wi-Fi uplink (re-run 14 Dec, 01:47 Dhaka)", "h2"),
    table([
        ["Check", "Result", "Evidence"],
        ["IP within 20 s at 13 dBm or less", "PASS", "IP after 3.2 s at 8 dBm (lowest step); signal -53 dBm"],
        ["Broker name resolves", "PASS", "39 ms"],
        ["Clock set by NTP", "PASS", "First try, 57 ms; matched the PC to within 1 s"],
        ["TCP to broker port 1883, 5/5", "PASS", "5/5, median 287 ms"],
        ["No drops in 120 s", "PASS", "25/25 samples connected, signal -54 to -49 dBm"],
    ], [50 * mm, 22 * mm, W - 72 * mm], status_col=1),
])]
story += [KeepTogether([
    P("Gate 3: MQTT link (14 Dec, 01:57-02:00 Dhaka)", "h2"),
    table([
        ["Check", "Result", "Evidence"],
        ["Connect with last will", "PASS", "Online 5.2 s after start; keepalive 60 s; will = 'offline'"],
        ["20 round trips PC -> gateway -> PC", "PASS", "20/20; median 0.85 s, 0.70-1.05 s"],
        ["Offline notice on an unclean drop", "PASS", "Radio cut at 01:58:17, broker posted 'offline' at 01:59:47 "
         "(90.0 s = 1.5 x keepalive)"],
        ["Reconnects by itself within 30 s", "PASS", "Back online 3.3 s after Wi-Fi returned"],
    ], [50 * mm, 22 * mm, W - 72 * mm], status_col=1),
])]
story += [KeepTogether([
    P("Gate 4: gateway program on the board (14 Dec, 02:08-02:17 Dhaka)", "h2"),
    table([
        ["Check", "Result", "Evidence"],
        ["Starts by itself", "PASS", "After a reset: online in 6 s. After a real power cut: back online at "
         "02:16:26 with no help, about 6 s after power-on"],
        ["Status page on port 80", "PASS", "HTTP 200 in 0.31 s; /api returns live JSON"],
        ["Topics on time", "PASS", "20 io messages, every 4.8-5.3 s (set to 5 s)"],
        ["No program errors in the serial log", "PASS", "Only the firmware's known PSRAM boot error (see findings)"],
        ["Remote outputs locked", "PASS", "Relay command over MQTT ignored, web relay POST refused; relays stayed off"],
        ["LED test command", "PASS", "led/set acknowledged; WIFI LED blink seen by eye"],
    ], [50 * mm, 22 * mm, W - 72 * mm], status_col=1),
])]
story += [KeepTogether([
    P("Gate 5: ESP32 end device through MQTT (14 Dec, 02:39-02:46 Dhaka)", "h2"),
    table([
        ["Check", "Result", "Evidence"],
        ["End device -> gateway, 10/10", "PASS", "13/13 commands answered, 0 lost (14/14 in the first run)"],
        ["Gateway -> end device, 10/10", "PASS", "23 io messages in 120 s, no gaps, plus every acknowledgement"],
        ["Delay under 2 s (95th percentile)", "PASS", "Round trip average 0.81 s, slowest 1.03 s"],
        ["30 min soak", "DEFERRED", "Postponed to a longer run (e.g. overnight) before field use"],
    ], [50 * mm, 22 * mm, W - 72 * mm], status_col=1),
])]

# ---------------------------------------------------------------- findings
story += [
    P("Findings", "h1"),
    *bullets([
        "<b>Wi-Fi needs its antenna.</b> Without it the board heard the router at -74 dBm but never got an IP at "
        "8, 11 or 13 dBm. With the TXWF-XPL-150 fitted: -53 dBm and an IP in 3.2 s at 8 dBm. Same cause and fix "
        "as in your June notes.",
        "<b>The EWD95M-2G4Hxx can't be the end device.</b> It is a 2.4 GHz E34 (GFSK) radio; the gateway's E22 "
        "is 433 MHz LoRa. Your analysis holds: the matching DTU is the EWD95M-400SL22 (RS485 or RS232), or a "
        "bare E22-400T22D with a USB-TTL adapter. The gateway's LoRa module is on Ebyte factory settings "
        "(433.125 MHz, address 0, 2.4 kbps, 22 dBm, transparent), so a factory-default E22 should talk to it "
        "with no setup (not yet tested). Note: the 27-byte packet limit applies to the 2.4 GHz model; the E22 "
        "sends up to 240 bytes per packet.",
        "<b>PSRAM is not used.</b> The factory firmware prints 'PSRAM chip not found' at every boot and leaves "
        "about 130 KB of heap. Ebyte's newer image 260717 (octal SPIRAM) should enable the 8 MB; flashing it "
        "erases the board's files. Planned as Gate 7.",
        "<b>Memory:</b> free heap swings between about 95 and 136 KB and recovers after garbage collection, which "
        "is normal for MicroPython. The soak run must confirm the high point stays level.",
        "<b>ESP32 DevKit browned out on USB</b> about 0.5 s after Wi-Fi started (its USB port vanished). Plugging "
        "it straight into the laptop fixed it. End devices need a solid supply.",
        "<b>AI1/AI2 read up to 0.54 mA with nothing wired</b> (floating input, assumed noise). Check with a real "
        "4-20 mA source.",
        "<b>Ebyte sample bugs:</b> AI.py uses an undefined variable for AI2; eth.py sets the same fixed MAC on "
        "every unit. Don't copy that MAC.",
    ]),
]

# ---------------------------------------------------------------- next
story += [
    P("Next steps", "h1"),
    *bullets([
        "Long soak (several hours, ideally overnight) with the gateway and the ESP32 end device: 0 reconnects, "
        "steady memory on both.",
        "RS485 echo test with the USB-RS485 stick (A to A/RX, B to B/TX), then a Modbus RTU sensor.",
        "Get a 433 MHz end device (E22-400T22D + USB-TTL, or EWD95M-400SL22) and run the LoRa gate at 10 dBm.",
        "Flash the 260717 PSRAM firmware and repeat Gates 1-4.",
        "Before any field use: check BTRC rules for 433 MHz at 22 dBm.",
    ]),
    P("Before production (security)", "h2"),
    P("The bench setup is deliberately open and must not ship as is. Needed: a private broker with TLS on "
      "port 8883 and a verified certificate, one login per device with topic-limited access, no shared default "
      "passwords (ETSI EN 303 645 provision 5.1), credentials from provisioning instead of a file, a login on "
      "the status page, signed OTA updates over HTTPS with rollback, and remote outputs enabled only behind "
      "that authentication."),
]

# ---------------------------------------------------------------- appendix
story += [
    P("Reference", "h1"),
    P("Pin map (Ebyte ECM50-A_Pin_List_V1.0)", "h2"),
    table([
        ["Function", "GPIO"],
        ["RS485 (UART1)", "TX 17, RX 18; direction switches automatically (no DE pin)"],
        ["LoRa E22-400T22D (UART2, 9600 8N1)", "TX 39, RX 40, M1 41 (0 normal / 1 config), AUX 42"],
        ["Ethernet W5500 (SPI1)", "SCK 12, MOSI 11, MISO 13, CS 47, INT 14, RST 48"],
        ["DI1 / DI2", "4 / 5"],
        ["Relays DO1 / DO2", "15 / 16"],
        ["AI1 / AI2 (4-20 mA)", "6 / 7, 150 ohm shunt: mA = uV / 150000"],
        ["LED RUN / LED WIFI", "21 / 45"],
        ["TF card (SPI2)", "CS 1, SCK 10, MISO 9, MOSI 46, CD 3"],
    ], [62 * mm, W - 62 * mm]),
    KeepTogether([P("MQTT topics (root borgo/ecm50/&lt;chip id&gt;)", "h2"),
    table([
        ["Topic", "Content"],
        ["status", "online / offline (retained; offline is the last will)"],
        ["io", "DI, AI (mA), relay states, uptime, free memory: every 5 s and on DI change"],
        ["lora, rs485", "Every received frame as hex and text"],
        ["led/set -> led/ack", "Safe test command: blinks the WIFI LED, echoes the payload"],
        ["do1/set, do2/set, lora/send, rs485/send", "Disabled unless ALLOW_REMOTE_OUTPUTS = True in config.py"],
    ], [62 * mm, W - 62 * mm])]),
    Spacer(1, 8),
    P("Full raw results, commands and logs: docs/TESTING.md in the Borgo-Gateway repo. Your earlier project notes "
      "(the antenna fix and the end-device analysis) saved a lot of time here. Thank you.", "small"),
]

doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                        topMargin=16 * mm, bottomMargin=17 * mm,
                        title="ECM50-A07 gateway bench test report", author="Alif, Borgo Labs",
                        subject="Bench test results, 11-14 Dec 2026")
doc.build(story, onFirstPage=footer, onLaterPages=footer)
print("wrote", OUT, OUT.stat().st_size, "bytes")
