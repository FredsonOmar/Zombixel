"""Read-only trace of the original box proof at its failing condition."""
import runpy
import sys
from pathlib import Path

def trace(frame, event, arg):
    if frame.f_code.co_name == 'box_proof' and event == 'line' and frame.f_lineno == 102:
        d = frame.f_locals
        print('BOX_DIAGNOSTIC', d['obj'].name, 'volume', d['volume'], 'expected', d['expected'],
              'difference', d['volume']-d['expected'], 'limit', max(1e-9, d['expected']*1e-5),
              'face_counts', dict(d['faces']), 'edge_counts', sorted(set(d['edges'].values())),
              'directed_mismatches', sum(d['directed'][v,u] != n for (u,v),n in list(d['directed'].items())))
    return trace

sys.settrace(trace)
runpy.run_path(str(Path(__file__).with_name('validate_exported_geometry.py')), run_name='__main__')
