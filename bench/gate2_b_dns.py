# Gate 2 step 3: DNS lookup of the broker.
import socket, time
t0 = time.ticks_ms()
ai = socket.getaddrinfo('broker.hivemq.com', 1883)
dt = time.ticks_diff(time.ticks_ms(), t0)
print('dns_ms:', dt)
for a in ai:
    print('addr:', a[-1])
G2_ADDR = ai[0][-1]
