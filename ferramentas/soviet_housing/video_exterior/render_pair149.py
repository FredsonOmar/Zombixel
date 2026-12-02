"""149 sequential native pair; no GUI scene or unrelated process changed."""
from pathlib import Path
import os,runpy


if __name__=='__main__':
    renderer=Path(__file__).with_name('render_compound149.py')
    for case in ('control_lowgrain149','candidate149'):
        os.environ['COMPOUND149_CASE']=case
        runpy.run_path(str(renderer),run_name='__main__')
    print('COMPOUND149_NATIVE_PAIR_COMPLETE',flush=True)
