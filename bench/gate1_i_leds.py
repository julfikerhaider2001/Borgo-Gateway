# Gate 1 step 9: LED check for the user. RUN (GPIO21) steady on, WIFI (GPIO45) blinks at 1 Hz
# (toggle every 500 ms) from machine.Timer(0), left running. Only GPIO21 and GPIO45 are driven.
from machine import Pin, Timer
_g1_run = Pin(21, Pin.OUT, value=1)
_g1_wifi = Pin(45, Pin.OUT, value=0)
_g1_tim = Timer(0)
_g1_tim.init(period=500, mode=Timer.PERIODIC, callback=lambda t: _g1_wifi.value(not _g1_wifi.value()))
import time
s = []
for i in range(6):
    s.append(_g1_wifi.value())
    time.sleep_ms(250)
print('RUN_gpio21:', _g1_run.value(), 'WIFI_gpio45_samples_250ms:', s)
print('timer0: running, period 500 ms (1 Hz blink)')
