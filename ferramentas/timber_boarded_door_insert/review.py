"""Own static boarded door insert adapter; reuses existing window-scoped viewer/lifecycle in place."""
from pathlib import Path
import importlib.util
import json
import sys
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/timber-boarded-door-insert/viewer'
MODEL=ROOT/'assets/environment_3d/timber_boarded_door_insert/porta_barricada.glb'
spec=importlib.util.spec_from_file_location('boarded_shared_review',ROOT/'ferramentas/rural_fence_stile/review.py')
shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared)
shared.HERE=HERE;shared.OUT=OUT;shared.MODEL=MODEL;shared.ASSET_ID='timber_boarded_door_insert'

def prepare():
    page,runtime,model,meta=shared.prepare()
    text=page.decode('utf8')
    assert text.count('rural-fence-stile')==1
    assert 'Passa-cerca rural' in text
    text=text.replace('rural-fence-stile','timber-boarded-door-insert').replace('Passa-cerca rural','Porta barricada')
    page=text.encode('utf8')
    shared.atomic_write(OUT/'review.html',page)

    return page,runtime,model,meta

if __name__=='__main__':
    shared.lifecycle.OUT=OUT
    shared.lifecycle.prepare=prepare
    shared.lifecycle.atomic_write=shared.atomic_write
    try:
        shared.lifecycle.main()
    except Exception:
        import traceback
        OUT.mkdir(parents=True,exist_ok=True)
        (OUT/'review-error.txt').write_text(traceback.format_exc(),encoding='utf8')
        raise
