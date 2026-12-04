"""One explicitly labeled observer memory sample, separate from canonical records."""
import argparse
import ctypes
from pathlib import Path
import time

from analysis import load_gzip, reconstruct
from campaign import write_new, budget
import history_index


def memory():
    class Counters(ctypes.Structure):
        _fields_ = [("cb", ctypes.c_ulong), ("faults", ctypes.c_ulong)] + [(name, ctypes.c_size_t) for name in ("peak", "working", "paged_peak", "paged", "nonpaged_peak", "nonpaged", "pagefile", "pagefile_peak")]
    import os
    if os.name != "nt":
        return {"unavailable": "Windows working-set instrumentation only"}
    c = Counters(); c.cb = ctypes.sizeof(c)
    process = ctypes.windll.kernel32.GetCurrentProcess
    process.restype = ctypes.c_void_p
    assert ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(process()), ctypes.byref(c), c.cb)
    return {"working_set_bytes": c.working, "process_peak_bytes": c.peak}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("initial", type=Path); parser.add_argument("final", type=Path)
    parser.add_argument("--index", type=Path, required=True); parser.add_argument("--output", type=Path, required=True)
    a = parser.parse_args()
    stages = [{"stage": "startup", **memory()}]
    initial, final = load_gzip(a.initial), load_gzip(a.final)
    stages.append({"stage": "decoded_checkpoint", **memory()})
    t = time.perf_counter(); result = reconstruct(initial, final)
    stages.append({"stage": "independent_ledger", "seconds": time.perf_counter() - t, **memory()})
    t = time.perf_counter(); history_index.build(final, a.index)
    stages.append({"stage": "built_derived_index", "seconds": time.perf_counter() - t, **memory()})
    history_index.verify(final, a.index)
    stages.append({"stage": "verified_index", **memory()})
    write_new(a.output, {"schema": "settlement-observer-memory-profile/v1", "config": result["config"], "stages": stages, "limit": "one Windows Python process; RSS/peak includes interpreter, decoded history, derived analysis and SQLite; allocator retention prevents subtracting stage RSS to isolate component heap"})
    budget(a.index.parent, 4 * 1024**3)
