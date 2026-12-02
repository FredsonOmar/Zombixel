"""Own static fictional opaque cure vial visual prop adapter; reuses existing window-scoped viewer/lifecycle in place."""
from pathlib import Path
import importlib.util
import json
import sys
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/rare-cure-vial/viewer'
MODEL=ROOT/'assets/environment_3d/rare_cure_vial/frasco_cura_rara.glb'
spec=importlib.util.spec_from_file_location('vial_shared_review',ROOT/'ferramentas/rural_fence_stile/review.py')
shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared)
shared.HERE=HERE;shared.OUT=OUT;shared.MODEL=MODEL;shared.ASSET_ID='rare_cure_vial'

def prepare():
    page,runtime,model,meta=shared.prepare()
    text=page.decode('utf8')
    assert text.count('rural-fence-stile')==1
    assert 'Passa-cerca rural' in text
    text=text.replace('rural-fence-stile','rare-cure-vial').replace('Passa-cerca rural','Frasco ficticio de cura rara')
    page=text.encode('utf8')
    shared.atomic_write(OUT/'review.html',page)
    # Bound only this small prop to its actual size; retain the shared renderer.
    code=runtime.decode('utf8')
    code=shared.replace_once(code,'height=Math.max(size.y,.1);radius=Math.max(fitted.getBoundingSphere(new THREE.Sphere()).radius,.2);','height=Math.max(size.y,1e-4);radius=Math.max(fitted.getBoundingSphere(new THREE.Sphere()).radius,1e-4);')
    runtime=code.encode('utf8')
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
