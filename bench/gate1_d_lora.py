# Gate 1 step 4: E22-400T22D register READ in config mode only. No antenna: never transmit.
# Order: M1=1 (config) -> wait -> UART -> write C1 00 09 (read command) -> read -> deinit UART -> M1=0.
# Nothing is ever written on UART2 while M1=0.
import time
from machine import Pin, UART
aux = Pin(42, Pin.IN)
print('M1_before:', Pin(41).value(), 'AUX_before:', aux.value())
m1 = Pin(41, Pin.OUT, value=1)
time.sleep_ms(200)
print('M1_now:', m1.value(), 'AUX_config:', aux.value())
reply = None
if m1.value() == 1:
    u = UART(2, 9600, tx=39, rx=40, timeout=100)
    try:
        while u.any():
            u.read()
        u.write(b'\xc1\x00\x09')
        t0 = time.ticks_ms()
        reply = b''
        while time.ticks_diff(time.ticks_ms(), t0) < 500 and len(reply) < 12:
            if u.any():
                reply += u.read()
            time.sleep_ms(10)
    finally:
        u.deinit()
else:
    print('ABORT: M1 not high, nothing written')
m1.value(0)
t0 = time.ticks_ms()
while not aux.value() and time.ticks_diff(time.ticks_ms(), t0) < 1000:
    time.sleep_ms(10)
time.sleep_ms(50)
print('reply_hex:', reply.hex() if reply is not None else None)
print('expected: c10009000000620017030000')
print('REG', 'MATCH' if reply is not None and reply.hex() == 'c10009000000620017030000' else 'MISMATCH')
print('M1_after:', m1.value(), 'AUX_after:', aux.value())
