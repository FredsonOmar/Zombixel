"""147: sharpen146's visible transition, not a model of hidden plaster backs."""
from pathlib import Path
import runpy
import numpy as np


def compose(original,substrate,source,c):
    layers=runpy.run_path(str(Path(__file__).with_name('surface_connected146.py')))['layers']
    old_config=dict(c,edge_width=c['previous_edge_width'])
    old_macro,old_a,old_b=layers(substrate.shape,old_config)
    macro,a,b=layers(substrate.shape,c)
    base=4.5+substrate.astype(float)
    low=base+c['grain_gain']*(original[:,:,2].astype(float)-base)
    assert np.array_equal((low+old_macro).astype('<f4'),source[:,:,2])
    candidate=source.copy()
    candidate[:,:,2]=(low+macro).astype('<f4')
    support=macro!=old_macro
    assert np.array_equal(candidate[~support],source[~support])
    return candidate,macro,old_macro,a,b,old_a,old_b,support
