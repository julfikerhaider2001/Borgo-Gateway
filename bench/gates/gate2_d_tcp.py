# Gate 2 step 5: 5 plain TCP connects to the broker on 1883 (5 s timeout), each closed straight away.
import socket, time
addr = socket.getaddrinfo('broker.hivemq.com', 1883)[0][-1]
print('target:', addr)
ms = []
for i in range(1, 6):
    s = socket.socket()
    s.settimeout(5)
    t0 = time.ticks_ms()
    try:
        s.connect(addr)
        dt = time.ticks_diff(time.ticks_ms(), t0)
        ms.append(dt)
        print('tcp %d: connected in %d ms' % (i, dt))
    except Exception as e:
        print('tcp %d: FAIL %r after %d ms' % (i, e, time.ticks_diff(time.ticks_ms(), t0)))
    finally:
        s.close()
    time.sleep_ms(500)
ms.sort()
print('tcp_ok: %d/5' % len(ms), 'median_ms:', ms[len(ms) // 2] if ms else None)
