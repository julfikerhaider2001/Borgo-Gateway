# ECM50-A07 gateway test: every port -> MQTT, plus a status page on port 80.
#
# Inputs : DI1/DI2, AI1/AI2 (4-20 mA), LoRa (E22-400T22D, transparent), RS485
# Outputs: relays DO1/DO2, LoRa send, RS485 send (from MQTT or the web page), only when
#          ALLOW_REMOTE_OUTPUTS = True. Off by default: on a public broker anyone could send them.
# Uplink : Ethernet (W5500) or Wi-Fi. Settings come from config.py (non-secret) first, then secrets.py.
#
# Pins are from ECM50-A_Pin_List_V1.0.xlsx (see ../vendor/ebyte-ecm50-a).
#
# MQTT topics, BASE = borgo/ecm50/<chip id>:
#   BASE/status          online / offline (retained, last will)
#   BASE/io              {"di":[..],"ai_mA":[..],"do":[..],"uptime_s":..}  every PERIOD_S and on DI change
#   BASE/lora            {"hex":..,"text":..}  every LoRa packet received
#   BASE/rs485           {"hex":..,"text":..}  every RS485 frame received
#   BASE/do1/set         send 1/0 (or ON/OFF) to switch relay 1   (do2 for relay 2)
#   BASE/lora/send       payload is sent over LoRa as-is
#   BASE/rs485/send      payload is sent out of RS485 as-is
#   BASE/led/set         any payload: echo it to BASE/led/ack at once, then blink the WIFI LED 3 times
#                        (always allowed: the safe remote command for tests)

import time, json, binascii, machine, network, gc
import asyncio
from machine import Pin, UART, ADC, SPI
from umqtt.simple import MQTTClient

try:
    import config
except ImportError:
    config = None
try:
    import secrets
except ImportError:
    secrets = None


def cfg(name, default=None):
    for m in (config, secrets):
        if m is not None and hasattr(m, name):
            return getattr(m, name)
    return default


UPLINK = cfg('UPLINK', 'eth')            # 'eth' or 'wifi'
MQTT_HOST = cfg('MQTT_HOST', 'broker.hivemq.com')
MQTT_PORT = cfg('MQTT_PORT', 1883)
RS485_BAUD = cfg('RS485_BAUD', 9600)
PERIOD_S = cfg('PERIOD_S', 5)
ALLOW_REMOTE_OUTPUTS = cfg('ALLOW_REMOTE_OUTPUTS', False)

UID = binascii.hexlify(machine.unique_id()).decode()
BASE = 'borgo/ecm50/' + UID

# ---- hardware (ECM50-A_Pin_List_V1.0) ----
di = [Pin(4, Pin.IN, Pin.PULL_DOWN), Pin(5, Pin.IN, Pin.PULL_DOWN)]
do = [Pin(15, Pin.OUT, value=0), Pin(16, Pin.OUT, value=0)]
ai = [ADC(Pin(6)), ADC(Pin(7))]
for a in ai:
    a.atten(ADC.ATTN_11DB)
led_run = Pin(21, Pin.OUT, value=0)
led_wifi = Pin(45, Pin.OUT, value=0)
Pin(41, Pin.OUT, value=0)                # LoRa M1 = 0: normal (transparent) mode; M0 is tied low
lora = UART(2, baudrate=9600, tx=39, rx=40)
rs485 = UART(1, baudrate=RS485_BAUD, tx=17, rx=18)

state = {'ip': None, 'uplink': UPLINK, 'mqtt': False, 'di': [0, 0], 'ai_mA': [0.0, 0.0],
         'do': [0, 0], 'lora_last': None, 'rs485_last': None, 'uptime_s': 0}
mq = None


def read_ma(i):
    # 150 ohm shunt on the board (Ebyte AI.py): mA = uV / 150 / 1000
    return round(ai[i].read_uv() / 150000, 2)


def as_payload(buf):
    try:
        text = buf.decode()
    except UnicodeError:
        text = None
    return {'hex': binascii.hexlify(buf).decode(), 'text': text}


def publish(sub, payload, retain=False):
    global mq
    if mq is None:
        return
    if not isinstance(payload, (str, bytes)):
        payload = json.dumps(payload)
    try:
        mq.publish(BASE + '/' + sub, payload, retain)
    except OSError:
        mq = None
        state['mqtt'] = False


def set_relay(n, on):
    do[n].value(1 if on else 0)
    state['do'] = [p.value() for p in do]
    publish('io', io_snapshot())


async def blink(msg):
    publish('led/ack', msg)          # ack on receipt, so round-trip timing excludes the blink
    for _ in range(3):
        led_wifi(0)
        await asyncio.sleep_ms(150)
        led_wifi(1)
        await asyncio.sleep_ms(150)
    led_wifi(1 if state['ip'] else 0)


def on_mqtt(topic, msg):
    t = topic.decode()[len(BASE) + 1:]
    if t == 'led/set':
        asyncio.create_task(blink(msg[:64]))
        return
    if not ALLOW_REMOTE_OUTPUTS:
        print('ignored (remote outputs disabled):', t)
        return
    if t in ('do1/set', 'do2/set'):
        set_relay(int(t[2]) - 1, msg.strip().upper() in (b'1', b'ON', b'TRUE'))
    elif t == 'lora/send':
        lora.write(msg)
    elif t == 'rs485/send':
        rs485.write(msg)


def mqtt_connect():
    global mq
    try:
        c = MQTTClient('ecm50-' + UID, MQTT_HOST, port=MQTT_PORT,
                       user=cfg('MQTT_USER'), password=cfg('MQTT_PASS'), keepalive=60)
        c.set_last_will(BASE + '/status', 'offline', retain=True)
        c.set_callback(on_mqtt)
        c.connect()
        c.subscribe(BASE + '/+/set')
        c.subscribe(BASE + '/+/send')
        mq = c
        state['mqtt'] = True
        publish('status', 'online', True)
        print('MQTT connected to', MQTT_HOST, '- topics under', BASE)
    except OSError as e:
        print('MQTT connect failed:', e)
        mq = None
        state['mqtt'] = False


def net_up():
    if UPLINK == 'wifi':
        nic = network.WLAN(network.STA_IF)
        nic.active(True)
        nic.config(txpower=cfg('WIFI_TXPOWER', 8))
        nic.connect(cfg('WIFI_SSID'), cfg('WIFI_PASS'))
    else:
        spi = SPI(1, sck=Pin(12), mosi=Pin(11), miso=Pin(13))
        nic = network.LAN(spi=spi, phy_type=network.PHY_W5500, phy_addr=0,
                          cs=Pin(47), int=Pin(14), reset=Pin(48))
        nic.active(True)
    t0 = time.ticks_ms()
    while not nic.isconnected():
        if time.ticks_diff(time.ticks_ms(), t0) > 20000:
            raise OSError('no link or no DHCP address on ' + UPLINK)
        time.sleep_ms(250)
    return nic


def io_snapshot():
    return {'di': state['di'], 'ai_mA': state['ai_mA'], 'do': state['do'], 'uptime_s': state['uptime_s'],
            'mem_free': gc.mem_free()}


async def io_task():
    last_pub = 0
    while True:
        now = time.ticks_ms()
        new_di = [p.value() for p in di]
        changed = new_di != state['di']
        state['di'] = new_di
        state['do'] = [p.value() for p in do]
        state['uptime_s'] = now // 1000
        if changed or time.ticks_diff(now, last_pub) >= PERIOD_S * 1000:
            state['ai_mA'] = [read_ma(0), read_ma(1)]
            publish('io', io_snapshot())
            led_run(not led_run())
            last_pub = now
        await asyncio.sleep_ms(100)


async def uart_task(u, name):
    # A frame ends after 50 ms of silence (fine for LoRa transparent mode and Modbus RTU at 9600).
    buf, last = b'', 0
    while True:
        n = u.any()
        if n:
            buf += u.read(n)
            last = time.ticks_ms()
        elif buf and time.ticks_diff(time.ticks_ms(), last) > 50:
            p = as_payload(buf)
            state[name + '_last'] = p
            print(name, p)
            publish(name, p)
            buf = b''
        await asyncio.sleep_ms(10)


async def mqtt_task():
    global mq
    while True:
        if mq is None:
            if state['ip']:
                mqtt_connect()
            await asyncio.sleep(5 if mq is None else 0)
        else:
            try:
                mq.check_msg()
            except OSError:
                mq = None
                state['mqtt'] = False
            await asyncio.sleep_ms(100)


PAGE = """<!doctype html><html><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>ECM50 gateway</title><style>
body{font:15px system-ui,-apple-system,sans-serif;margin:24px;max-width:560px;color:#1d1d1f;background:#f5f5f7}
h1{font-size:22px;letter-spacing:-.02em;margin:0 0 4px}small{color:#6e6e73}
.card{background:#fff;border-radius:14px;padding:14px 16px;margin:12px 0}
pre{white-space:pre-wrap;word-break:break-all;margin:0}
button{font:inherit;border:0;border-radius:10px;padding:10px 16px;margin:4px 6px 0 0;background:#0071e3;color:#fff}
button:active{transform:scale(.96);opacity:.85}
@media (prefers-color-scheme:dark){body{background:#000;color:#f5f5f7}.card{background:#1c1c1e}}
</style></head><body><h1>ECM50-A07 gateway</h1><small>%s</small>
<div class=card><pre id=s>loading...</pre></div>
<div class=card>Relays<br>
<button onpointerdown="r(1,1)">DO1 on</button><button onpointerdown="r(1,0)">DO1 off</button><br>
<button onpointerdown="r(2,1)">DO2 on</button><button onpointerdown="r(2,0)">DO2 off</button></div>
<script>
function r(n,v){fetch('/do'+n+'/'+v,{method:'POST'}).then(u)}
function u(){fetch('/api').then(x=>x.json()).then(j=>{document.getElementById('s').textContent=JSON.stringify(j,null,1)})}
u();setInterval(u,1000)
</script></body></html>"""


async def http(reader, writer):
    try:
        line = await reader.readline()
        while True:
            h = await reader.readline()
            if h in (b'\r\n', b'\n', b''):
                break
        parts = line.decode().split()
        method, path = (parts[0], parts[1]) if len(parts) > 1 else ('GET', '/')
        ctype, body = 'application/json', None
        if method == 'POST' and path[:3] == '/do' and len(path) == 6:   # /do1/1
            if ALLOW_REMOTE_OUTPUTS:
                set_relay(int(path[3]) - 1, path[5] == '1')
                body = json.dumps(state['do'])
            else:
                body = json.dumps({'error': 'relays disabled (ALLOW_REMOTE_OUTPUTS = False)'})
        elif path == '/api':
            body = json.dumps(state)
        else:
            ctype, body = 'text/html', PAGE % BASE
        writer.write('HTTP/1.0 200 OK\r\nContent-Type: %s\r\nConnection: close\r\n\r\n' % ctype)
        writer.write(body)
        await writer.drain()
    except Exception as e:
        print('http error', e)
    finally:
        writer.close()
        await writer.wait_closed()


async def main():
    print('ECM50 gateway test, id', UID, 'uplink', UPLINK, 'remote outputs', ALLOW_REMOTE_OUTPUTS)
    try:
        nic = net_up()
        state['ip'] = nic.ifconfig()[0]
        led_wifi(1)
        print('Network up: open http://%s/' % state['ip'])
        await asyncio.start_server(http, '0.0.0.0', 80)
    except OSError as e:
        print('Network failed:', e, '- running I/O and radios offline')
    asyncio.create_task(io_task())
    asyncio.create_task(uart_task(lora, 'lora'))
    asyncio.create_task(uart_task(rs485, 'rs485'))
    asyncio.create_task(mqtt_task())
    while True:
        await asyncio.sleep(3600)


asyncio.run(main())
