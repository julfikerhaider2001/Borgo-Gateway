# Gate 1 step 7: BLE PASSIVE scan for 5 s (no scan requests, no advertising, no connections).
import bluetooth, time
_IRQ_SCAN_RESULT = 5
_IRQ_SCAN_DONE = 6
cnt = [0]
addrs = set()
done = [False]

def _irq(ev, data):
    if ev == _IRQ_SCAN_RESULT:
        cnt[0] += 1
        addrs.add(bytes(data[1]))
    elif ev == _IRQ_SCAN_DONE:
        done[0] = True

ble = bluetooth.BLE()
try:
    ble.active(True)
    print('ble_active:', ble.active())
    ble.irq(_irq)
    ble.gap_scan(5000, 30000, 30000, False)
    t0 = time.ticks_ms()
    while not done[0] and time.ticks_diff(time.ticks_ms(), t0) < 8000:
        time.sleep_ms(100)
    print('scan_done_event:', done[0])
except Exception as e:
    print('BLE ERROR', repr(e))
finally:
    try:
        ble.gap_scan(None)
    except Exception:
        pass
    ble.irq(None)
    ble.active(False)
print('ble_active_after:', ble.active())
print('adv_count:', cnt[0], 'unique_addr:', len(addrs))
