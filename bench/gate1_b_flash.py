# Gate 1 step 2: flash filesystem write/read of a 64 KB deterministic pattern. Deletes the file again.
import os, time, hashlib, binascii, gc
P = '/_g1.bin'
N = 64            # chunks
CH = 1024         # bytes per chunk
base = bytes(((j * 7 + 13) & 0xFF) for j in range(CH))
buf = bytearray(CH)

def chunk(k):
    buf[:] = base
    buf[0] = k & 0xFF
    buf[1] = (k ^ 0xA5) & 0xFF
    return buf

hw = hashlib.sha256()
for k in range(N):
    hw.update(chunk(k))
h_written = binascii.hexlify(hw.digest()).decode()

t0 = time.ticks_us()
with open(P, 'wb') as f:
    for k in range(N):
        f.write(chunk(k))
t_w = time.ticks_diff(time.ticks_us(), t0)

hr = hashlib.sha256()
rb = bytearray(CH)
size = 0
t0 = time.ticks_us()
with open(P, 'rb') as f:
    while True:
        n = f.readinto(rb)
        if not n:
            break
        hr.update(memoryview(rb)[:n])
        size += n
t_r = time.ticks_diff(time.ticks_us(), t0)
h_read = binascii.hexlify(hr.digest()).decode()

kb = N * CH / 1024
print('size_written:', N * CH, 'size_read:', size, 'stat:', os.stat(P)[6])
print('sha_written:', h_written)
print('sha_read:   ', h_read)
print('HASH', 'MATCH' if h_written == h_read and size == N * CH else 'MISMATCH')
print('write_ms: %.1f  write_KBps: %.1f' % (t_w / 1000, kb / (t_w / 1e6)))
print('read_ms:  %.1f  read_KBps:  %.1f' % (t_r / 1000, kb / (t_r / 1e6)))
os.remove(P)
print('listing:', [e[0] for e in os.ilistdir('/')])
del base, buf, rb, hw, hr
gc.collect()
