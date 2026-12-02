"""Publish an inspected immutable candidate without replacing another revision."""
from pathlib import Path
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent;OUT=ROOT/'output/arched-metal-shelter';MODEL=OUT/'round-a/abrigo_metalico_curvo.glb';TARGET=ROOT/'assets/environment_3d/arched_metal_shelter/abrigo_metalico_curvo.glb'


def main():
    owner=json.loads((HERE/'ownership.json').read_text())
    if owner['owner']!='bus-guardhouse-dock-gantry-sequence' or owner['status'] not in ('reserved','delivered_pending_visual_review'):raise ValueError('Invalid publication owner')
    subprocess.run([sys.executable,str(HERE/'test_assets.py')],cwd=ROOT,check=True)
    digest=hashlib.sha256(MODEL.read_bytes()).hexdigest();repeat=json.loads((OUT/'determinism.json').read_text())
    if not repeat['identical'] or repeat['round_a']!=digest or repeat['round_b']!=digest:raise ValueError('Repeatability is not for this candidate')
    if TARGET.exists() and hashlib.sha256(TARGET.read_bytes()).hexdigest()!=digest:raise ValueError('Canonical revision differs; explicit replacement required')
    spec=importlib.util.spec_from_file_location('_curved_export_bounds',ROOT/'ferramentas/industrial_gantry_crane/validation.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v);_,objects=v.extract(MODEL)
    lo=[min(o['lo'][i] for o in objects.values()) for i in range(3)];hi=[max(o['hi'][i] for o in objects.values()) for i in range(3)]
    meta=json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf-8'));meta['measured_export_bounds_z_up']=[lo,hi]
    TARGET.parent.mkdir(parents=True,exist_ok=True);temp=TARGET.with_suffix('.glb.publishing');temp.write_bytes(MODEL.read_bytes())
    if hashlib.sha256(temp.read_bytes()).hexdigest()!=digest:raise ValueError('Publication copy differs')
    os.replace(temp,TARGET);mt=TARGET.with_suffix('.asset.json.publishing');mt.write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');os.replace(mt,TARGET.with_suffix('.asset.json'))
    result={'model':TARGET.relative_to(ROOT).as_posix(),'sha256':digest,'bounds_z_up':[lo,hi],'bytes':TARGET.stat().st_size};(OUT/'publication.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))


if __name__=='__main__':main()
