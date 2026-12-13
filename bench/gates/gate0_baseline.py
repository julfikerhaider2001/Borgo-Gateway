# Gate 0 baseline: read-only snapshot of the ECM50-A07 (MicroPython).
# Run: powershell.exe -NoProfile -ExecutionPolicy Bypass -File bench/tools/mpexec.ps1 -CodeFile bench/gates/gate0_baseline.py
# Touches no pins, radios or files: it only reads.
import sys, os, gc, machine, binascii
try:
    import esp
except ImportError:
    esp = None

print('implementation:', sys.implementation)
print('version:', sys.version)
print('uname:', os.uname())
print('freq_hz:', machine.freq())
gc.collect()
print('mem_free:', gc.mem_free(), 'mem_alloc:', gc.mem_alloc())
print('unique_id:', binascii.hexlify(machine.unique_id()).decode())
RC = {getattr(machine, n): n for n in ('PWRON_RESET', 'HARD_RESET', 'WDT_RESET',
      'DEEPSLEEP_RESET', 'SOFT_RESET') if hasattr(machine, n)}
rc = machine.reset_cause()
print('reset_cause:', rc, RC.get(rc, '?'))
print('flash_size:', esp.flash_size() if esp else 'n/a')
s = os.statvfs('/')
print('statvfs_bsize:', s[0], 'blocks:', s[2], 'free_blocks:', s[3],
      'total_kb:', s[0] * s[2] // 1024, 'free_kb:', s[0] * s[3] // 1024)


def walk(d):
    for e in os.ilistdir(d):
        name, typ = e[0], e[1]
        p = (d.rstrip('/') + '/' + name)
        if typ == 0x4000:
            print('dir :', p)
            walk(p)
        else:
            print('file:', p, os.stat(p)[6])


walk('/')
print('baseline_done')
