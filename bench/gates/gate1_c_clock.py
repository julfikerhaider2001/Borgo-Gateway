# Gate 1 step 3: RTC set/read over 2 s, ticks_ms progression, MCU temperature.
import time, machine, esp32
rtc = machine.RTC()
rtc.datetime((2026, 12, 11, 4, 12, 0, 0, 0))
t0 = time.ticks_ms()
a = rtc.datetime()
time.sleep(2)
b = rtc.datetime()
dt_ms = time.ticks_diff(time.ticks_ms(), t0)
print('rtc_after_set:', a)
print('rtc_after_2s: ', b)
secs = lambda d: d[4] * 3600 + d[5] * 60 + d[6] + d[7] / 1e6
print('rtc_delta_s: %.3f' % (secs(b) - secs(a)))
print('ticks_ms_delta:', dt_ms)
try:
    print('mcu_temperature_C:', esp32.mcu_temperature())
except Exception as e:
    print('mcu_temperature_C: ERROR', repr(e))
