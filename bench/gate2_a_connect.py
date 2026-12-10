# Gate 2 step 2: Wi-Fi connect with DHCP. No antenna: start at 8 dBm, retry at 11 then 13, never above 13.
# Never prints the SSID or password: only "connected" / "not connected" plus status codes.
import network, time
import secrets
MAX_DBM = 13
wlan = network.WLAN(network.STA_IF)
wlan.active(True)
G2_TXPOWER = None
G2_CONNECT_MS = None
for p in (8, 11, 13):
    wlan.config(txpower=p)
    tp = wlan.config('txpower')
    if tp > MAX_DBM + 0.25:
        print('ABORT: txpower read back', tp, '> 13 dBm')
        break
    t0 = time.ticks_ms()
    wlan.connect(secrets.WIFI_SSID, secrets.WIFI_PASS)
    while not wlan.isconnected() and time.ticks_diff(time.ticks_ms(), t0) < 20000:
        time.sleep_ms(100)
    dt = time.ticks_diff(time.ticks_ms(), t0)
    if wlan.isconnected():
        G2_TXPOWER, G2_CONNECT_MS = tp, dt
        print('txpower %.2f dBm: connected, IP after %d ms' % (tp, dt))
        break
    print('txpower %.2f dBm: not connected after %d ms, status %s' % (tp, dt, wlan.status()))
    wlan.disconnect()
    time.sleep_ms(500)
if wlan.isconnected():
    print('txpower_after_connect_dBm:', wlan.config('txpower'))
    ip, mask, gw, dns = wlan.ifconfig()
    print('ip:', ip, 'netmask:', mask, 'gateway:', gw, 'dns:', dns)
    print('rssi_dBm:', wlan.status('rssi'))
    print('hostname:', network.hostname())
    print('status:', wlan.status())
else:
    wlan.disconnect()
    wlan.active(False)
    print('RESULT: not connected, Wi-Fi turned off')
del secrets
