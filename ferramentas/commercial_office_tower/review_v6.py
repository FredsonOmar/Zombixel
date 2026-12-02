"""Presentation06: optical glass shader over retained GLB04, not a changed model."""
from pathlib import Path
import hashlib,importlib.util,json,sys
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/commercial-office-tower/revision-06'
sys.path.insert(0,str(ROOT/'ferramentas'))
import review_glock19 as lifecycle
spec=importlib.util.spec_from_file_location('commercial_v3_resource_audit',ROOT/'ferramentas/fuel_station/validate.py')
audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)

def prepare():
    pointer=json.loads((HERE/'current-v6.json').read_text(encoding='utf8'))
    model=(ROOT/pointer['model']).resolve();model.relative_to(ROOT)
    meta=json.loads((ROOT/pointer['metadata']).read_text(encoding='utf8'))
    digest=hashlib.sha256(model.read_bytes()).hexdigest()
    if digest!=meta['sha256'] or digest!=pointer['sha256']:raise ValueError('Modelo diverge da revisão selecionada')
    if meta['floor_count']!=10 or meta['revision_id']!='04':raise ValueError('Inventário/revisão incorretos')
    result=audit.Audit(model).run()
    if result['errors'] or result['warnings']:raise ValueError(json.dumps(result))
    import struct
    base=(ROOT/'assets/environment_3d/commercial_office_tower/edificio_comercial_10_andares.glb').read_bytes()
    size=struct.unpack_from('<I',base,12)[0];base_doc=json.loads(base[20:20+size])
    data={'model':{'url':'/asset.glb','sha256':digest,'floor_count':10,'roof_elevation':meta['roof_elevation'],'baseline_materials':base_doc['materials']}}
    page=(HERE/'viewer_v6.html').read_text(encoding='utf8').replace('__MODEL_JSON__',json.dumps(data,ensure_ascii=False)).encode('utf8')
    runtime=(HERE/'facade_glass_v6.js').read_bytes()+b'\n'+(HERE/'viewer_v6.js').read_bytes()
    for path,content in [(OUT/'review.html',page),(OUT/'review-runtime.js',runtime)]:
        if not path.exists() or path.read_bytes()!=content:lifecycle.atomic_write(path,content)
    return page,runtime,model,meta

if __name__=='__main__':
    lifecycle.OUT=OUT;lifecycle.prepare=prepare
    try:lifecycle.main()
    except Exception:
        import traceback
        (OUT/'review-error.txt').write_text(traceback.format_exc(),encoding='utf8');raise
