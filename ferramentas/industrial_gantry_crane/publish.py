"""Publish only the verified current-hash candidate, never a raw export."""
from pathlib import Path
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent;OUT=ROOT/'output/industrial-gantry-crane'
MODEL=OUT/'staging/guindaste_portico.glb';TARGET=ROOT/'assets/environment_3d/industrial_gantry_crane/guindaste_portico.glb'


def main():
    claim=json.loads((HERE/'ownership.json').read_text())
    if claim['owner']!='bus-shelter-guardhouse-loading-dock-sequence' or claim['status'] not in ('reserved','delivered_pending_visual_review'):raise ValueError('Foreign or unsupported claim')
    subprocess.run([sys.executable,str(HERE/'test_assets.py')],cwd=ROOT,check=True)
    meta=json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf-8'));digest=hashlib.sha256(MODEL.read_bytes()).hexdigest()
    repeat=json.loads((OUT/'determinism.json').read_text());assert repeat['identical'] and repeat['before']==repeat['after']==digest
    if TARGET.exists() and hashlib.sha256(TARGET.read_bytes()).hexdigest()!=digest:raise RuntimeError('Refuse replacement of a different canonical revision')
    spec=importlib.util.spec_from_file_location('_publish_bounds',HERE/'validation.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);_,objects=module.extract(MODEL)
    lo=[min(o['lo'][i] for o in objects.values()) for i in range(3)];hi=[max(o['hi'][i] for o in objects.values()) for i in range(3)]
    meta['measured_export_bounds_z_up']=[lo,hi]
    TARGET.parent.mkdir(parents=True,exist_ok=True)
    temp=TARGET.with_suffix('.glb.publishing');temp.write_bytes(MODEL.read_bytes())
    if hashlib.sha256(temp.read_bytes()).hexdigest()!=digest:raise RuntimeError('Publication copy differs')
    os.replace(temp,TARGET)
    metatemp=TARGET.with_suffix('.asset.json.publishing');metatemp.write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');os.replace(metatemp,TARGET.with_suffix('.asset.json'))
    result={'model':TARGET.relative_to(ROOT).as_posix(),'sha256':digest,'bytes':TARGET.stat().st_size,'bounds_z_up':[lo,hi],'geometry_and_render_tests_passed':True}
    (OUT/'publication.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result))


if __name__=='__main__':main()
