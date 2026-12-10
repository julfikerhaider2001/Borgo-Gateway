# Gate 1 step 8: heap after all checks.
import gc
gc.collect()
HEAP_END = gc.mem_free()
print('HEAP_END:', HEAP_END, 'mem_alloc:', gc.mem_alloc())
try:
    print('HEAP_START:', HEAP_START, 'change_pct: %.2f' % ((HEAP_END - HEAP_START) * 100 / HEAP_START))
except NameError:
    print('HEAP_START not in globals (compare by hand)')
