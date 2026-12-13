# Gate 2 diagnostic: 8 dBm scan; is the configured network visible? Prints yes/no only, never the SSID.
import network, secrets
w = network.WLAN(network.STA_IF)
w.active(True)
w.config(txpower=8)
print('txpower_dBm:', w.config('txpower'))
res = w.scan()
w.active(False)
target = secrets.WIFI_SSID.encode() if isinstance(secrets.WIFI_SSID, str) else secrets.WIFI_SSID
print('ssid_is_placeholder:', secrets.WIFI_SSID == 'your-wifi', 'pass_is_placeholder:', secrets.WIFI_PASS == 'your-password')
hits = [r for r in res if r[0] == target]
print('ap_count:', len(res), 'target_visible:', bool(hits))
for r in hits:
    print('target: ch=%d rssi=%d authmode=%d hidden=%s' % (r[2], r[3], r[4], r[5]))
print('wlan_active_after:', w.active())
del secrets, target
