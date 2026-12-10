# Gate 1 step 6: Wi-Fi scan at txpower 8 dBm. Never connects. Radio off afterwards.
import network
w = network.WLAN(network.STA_IF)
w.active(True)
ok = False
try:
    w.config(txpower=8)
    print('txpower_dBm:', w.config('txpower'))
    ok = True
except Exception as e:
    print('txpower: NOT ACCEPTED', repr(e), '-> scan skipped')
res = []
if ok:
    try:
        res = w.scan()
    except Exception as e:
        print('scan ERROR', repr(e))
w.active(False)
print('wlan_active_after:', w.active())
print('ap_count:', len(res))
res.sort(key=lambda r: r[3], reverse=True)
for r in res[:5]:
    ssid = r[0].decode('utf-8', 'replace') or '<hidden>'
    print('AP: ssid=%r ch=%d rssi=%d' % (ssid, r[2], r[3]))
