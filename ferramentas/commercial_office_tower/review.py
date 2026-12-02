"""Asset-owned read-only viewer. Checks on open, no source polling.
Shared window lifecycle is unchanged; Edge and loopback close together.
"""
from pathlib import Path
import hashlib, importlib.util, json, sys
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/commercial-office-tower'
sys.path.insert(0,str(ROOT/'ferramentas'))
import review_glock19 as lifecycle
spec=importlib.util.spec_from_file_location('commercial_resource_audit',ROOT/'ferramentas/fuel_station/validate.py')
audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)

def prepare():
    pointer=json.loads((HERE/'current.json').read_text(encoding='utf8'))
    model=(ROOT/pointer['model']).resolve();model.relative_to(ROOT)
    meta=json.loads((ROOT/pointer['metadata']).read_text(encoding='utf8'))
    digest=hashlib.sha256(model.read_bytes()).hexdigest()
    if digest!=meta['sha256'] or digest!=pointer['sha256']:raise ValueError('Modelo diverge do recibo selecionado')
    if meta['floor_count']!=30:raise ValueError('Inventário de pavimentos incorreto')
    result=audit.Audit(model).run()
    if result['errors'] or result['warnings']:raise ValueError(json.dumps(result))
    page=(HERE/'viewer.html').read_text(encoding='utf8').replace('__MODEL_JSON__',json.dumps({'model':{'url':'/asset.glb','sha256':digest}},ensure_ascii=False)).encode('utf8')
    runtime=(HERE/'viewer.js').read_bytes()
    for path,data in [(OUT/'review.html',page),(OUT/'review-runtime.js',runtime)]:
        if not path.exists() or path.read_bytes()!=data:lifecycle.atomic_write(path,data)
    return page,runtime,model,meta

if __name__=='__main__':
    lifecycle.OUT=OUT;lifecycle.prepare=prepare
    try:lifecycle.main()
    except Exception:
        import traceback
        (OUT/'review-error.txt').write_text(traceback.format_exc(),encoding='utf8')
        raise
