"""Own static boarded window insert adapter; reuses existing window-scoped viewer/lifecycle in place."""
from pathlib import Path
import importlib.util
import json
import sys
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/boarded-window-insert/viewer'
MODEL=ROOT/'assets/environment_3d/boarded_window_insert/janela_barricada.glb'
spec=importlib.util.spec_from_file_location('window_shared_review',ROOT/'ferramentas/rural_fence_stile/review.py')
shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared)
shared.HERE=HERE;shared.OUT=OUT;shared.MODEL=MODEL;shared.ASSET_ID='boarded_window_insert'

def prepare():
    page,runtime,model,meta=shared.prepare()
    text=page.decode('utf8')
    assert text.count('rural-fence-stile')==1
    assert 'Passa-cerca rural' in text
    text=text.replace('rural-fence-stile','boarded-window-insert').replace('Passa-cerca rural','Janela barricada')
    page=text.encode('utf8')
    shared.atomic_write(OUT/'review.html',page)
    runtime=shared.replace_once(runtime.decode('utf8'),
        'key.shadow.mapSize.set(2048,2048);key.shadow.camera.left=-3;key.shadow.camera.right=3;key.shadow.camera.top=3;key.shadow.camera.bottom=-3;key.shadow.bias=-.00003;',
        'key.shadow.mapSize.set(2048,2048);key.shadow.camera.left=-2.3;key.shadow.camera.right=2.3;key.shadow.camera.top=2.3;key.shadow.camera.bottom=-2.3;key.shadow.camera.near=8;key.shadow.camera.far=20;key.shadow.bias=-.00003;key.shadow.normalBias=.002;key.shadow.camera.updateProjectionMatrix();').encode('utf8')
    runtime=shared.replace_once(runtime.decode('utf8'),'n.castShadow=true;n.receiveShadow=true','n.castShadow=true;n.receiveShadow=false').encode('utf8')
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
