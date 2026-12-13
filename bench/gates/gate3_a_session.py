# Gate 3: MQTT link. One run on the gateway, driven by bench/gates/gate3_pc.sh on the PC.
#  G3.1 connect to broker.hivemq.com:1883 (keepalive 60 s) with last will "offline" on <root>/status, publish "online"
#  G3.2 echo every <root>/bench/ping payload to <root>/bench/pong for ECHO_S seconds (PC times the round trips)
#  G3.3 publish <root>/bench/cut, then turn the Wi-Fi radio off WITHOUT an MQTT disconnect (unclean drop);
#       the broker should publish the last will after about 1.5 x keepalive. Radio stays off OFF_S seconds.
#  G3.4 radio back on: reconnect Wi-Fi + MQTT automatically, publish "online", report the time it took.
#  Then a clean MQTT disconnect (no last will) and Wi-Fi off.
# Public broker: only test strings are sent. No relays. Wi-Fi TX power 8 dBm, at most 13 dBm.
# Never prints the SSID or password.
import network, time, machine, ubinascii
from umqtt.simple import MQTTClient
import secrets

ROOT = b'borgo/ecm50/' + ubinascii.hexlify(machine.unique_id())
T_STATUS = ROOT + b'/status'
T_PING = ROOT + b'/bench/ping'
T_PONG = ROOT + b'/bench/pong'
T_CUT = ROOT + b'/bench/cut'
CLIENT_ID = b'ecm50-' + ubinascii.hexlify(machine.unique_id()) + b'-bench'
KEEPALIVE = 60
ECHO_S = 60
OFF_S = 120
MAX_DBM = 13

wlan = network.WLAN(network.STA_IF)


def wifi_up(limit_ms=30000):
    wlan.active(True)
    t0 = time.ticks_ms()
    for p in (8, 11, 13):
        wlan.config(txpower=p)
        if wlan.config('txpower') > MAX_DBM + 0.25:
            print('ABORT: txpower above 13 dBm')
            return None
        wlan.connect(secrets.WIFI_SSID, secrets.WIFI_PASS)
        while not wlan.isconnected() and time.ticks_diff(time.ticks_ms(), t0) < limit_ms:
            time.sleep_ms(100)
        if wlan.isconnected():
            return wlan.config('txpower')
        wlan.disconnect()
    return None


def mqtt_up():
    c = MQTTClient(CLIENT_ID, 'broker.hivemq.com', port=1883, keepalive=KEEPALIVE)
    c.set_last_will(T_STATUS, b'offline', retain=False, qos=1)
    c.connect()
    c.publish(T_STATUS, b'online', qos=1)
    return c


pongs = 0


def on_msg(topic, msg):
    global pongs
    if topic == T_PING:
        client.publish(T_PONG, msg)
        pongs += 1


# G3.1
t0 = time.ticks_ms()
tp = wifi_up()
if tp is None:
    print('G3 ABORT: Wi-Fi did not connect')
    wlan.active(False)
    raise SystemExit
t_wifi = time.ticks_diff(time.ticks_ms(), t0)
client = mqtt_up()
t_mqtt = time.ticks_diff(time.ticks_ms(), t0)
print('G3.1 wifi_ms: %d txpower: %.1f rssi: %d mqtt_online_ms: %d' % (t_wifi, tp, wlan.status('rssi'), t_mqtt))
print('client_id:', CLIENT_ID.decode(), 'keepalive:', KEEPALIVE)

# G3.2
client.set_callback(on_msg)
client.subscribe(T_PING)
t0 = time.ticks_ms()
while time.ticks_diff(time.ticks_ms(), t0) < ECHO_S * 1000:
    client.check_msg()
    time.sleep_ms(10)
print('G3.2 echoed: %d' % pongs)

# G3.3: unclean drop
client.publish(T_CUT, b'radio off now, no disconnect')
time.sleep_ms(300)
wlan.active(False)
try:
    client.sock.close()
except Exception:
    pass
print('G3.3 radio off for %d s, no MQTT disconnect sent' % OFF_S)
time.sleep(OFF_S)

# G3.4: automatic reconnect
t0 = time.ticks_ms()
tp = wifi_up()
if tp is None:
    print('G3.4 FAIL: Wi-Fi did not come back within 30 s')
else:
    t_wifi = time.ticks_diff(time.ticks_ms(), t0)
    try:
        client = mqtt_up()
        t_mqtt = time.ticks_diff(time.ticks_ms(), t0)
        print('G3.4 wifi_ms: %d mqtt_online_ms: %d rssi: %d' % (t_wifi, t_mqtt, wlan.status('rssi')))
        time.sleep_ms(500)
        client.disconnect()
        time.sleep_ms(1500)  # let the DISCONNECT packet leave before the radio goes off
        print('clean disconnect sent (no last will expected)')
    except Exception as e:
        print('G3.4 FAIL: MQTT reconnect %r' % (e,))

wlan.active(False)
print('wlan_active:', wlan.active())
del secrets
