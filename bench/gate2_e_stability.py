# Gate 2 step 6: stay connected 120 s, sample isconnected() and RSSI every 5 s (25 samples, t = 0..120 s).
import network, time
wlan = network.WLAN(network.STA_IF)
rs = []
drops = 0
prev = True
for i in range(25):
    c = wlan.isconnected()
    r = wlan.status('rssi') if c else None
    if c:
        rs.append(r)
    if prev and not c:
        drops += 1
    prev = c
    print('t=%3d s connected=%d rssi=%s' % (i * 5, c, r))
    if i < 24:
        time.sleep(5)
rs.sort()
print('samples: %d connected: %d drops: %d' % (25, len(rs), drops))
if rs:
    print('rssi_min: %d rssi_median: %d rssi_max: %d' % (rs[0], rs[len(rs) // 2], rs[-1]))
