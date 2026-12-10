# Gate 1 step 1: identity and heap right after machine.reset() (read-only).
import sys, gc, machine, binascii
RC = {getattr(machine, n): n for n in ('PWRON_RESET', 'HARD_RESET', 'WDT_RESET',
      'DEEPSLEEP_RESET', 'SOFT_RESET') if hasattr(machine, n)}
rc = machine.reset_cause()
print('reset_cause:', rc, RC.get(rc, '?'))
print('implementation:', sys.implementation)
print('freq_hz:', machine.freq())
print('unique_id:', binascii.hexlify(machine.unique_id()).decode())
gc.collect()
HEAP_START = gc.mem_free()
print('HEAP_START:', HEAP_START, 'mem_alloc:', gc.mem_alloc())
