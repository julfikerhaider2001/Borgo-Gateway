# Gate 2 step 4: NTP (ntptime, default host), up to 3 attempts. Sets the RTC to UTC.
import ntptime, time
ok = False
for i in range(1, 4):
    t0 = time.ticks_ms()
    try:
        ntptime.settime()
        print('ntp attempt %d: OK in %d ms' % (i, time.ticks_diff(time.ticks_ms(), t0)))
        ok = True
        break
    except Exception as e:
        print('ntp attempt %d: %r' % (i, e))
        time.sleep(1)
t = time.localtime()
print('utc: %04d-%02d-%02d %02d:%02d:%02d' % t[:6])
print('NTP', 'OK' if ok and t[0] == 2026 else 'FAIL')
