"""Gate publication on real final tests, repeatability and decoded renders."""
from pathlib import Path
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
from PIL import Image
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/timber-fishing-pier';MODEL=OUT/'round-a/pier_madeira.glb'
TARGET=ROOT/'assets/environment_3d/timber_fishing_pier/pier_madeira.glb'
OWNER='bus-guardhouse-dock-gantry-sequence'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def guard():
    c=read(HERE/'ownership.json')
    if c['owner']!=OWNER or c['asset_id']!='timber_fishing_pier' or c['status'] not in ('reserved','delivered_pending_visual_review'):raise ValueError('Foreign or released claim')


def main():
    guard();subprocess.run([sys.executable,str(HERE/'test_assets.py')],cwd=ROOT,check=True)
    digest=sha(MODEL);meta=read(MODEL.with_suffix('.asset.json'))
    if (meta['id'],meta['owner'],meta['sha256'])!=('timber_fishing_pier',OWNER,digest):raise ValueError('Sidecar schema/identity mismatch')
    repeat=read(OUT/'determinism.json')
    if not repeat['identical'] or repeat['round_a']!=digest or repeat['round_b']!=digest:raise ValueError('Unverified repeatability')
    if meta['recipe_sha256']!=sha(HERE/'build.py'):raise ValueError('Recipe changed')
    renders=read(OUT/'render-manifest.json')
    if renders['model_sha256']!=digest or sorted(e['view'] for e in renders['images'])!=['detail','front','rear','top']:raise ValueError('Incomplete/stale views')
    for e in renders['images']:
        p=(ROOT/e['file']).resolve()
        if not p.is_relative_to(OUT.resolve()) or sha(p)!=e['sha256']:raise ValueError('Invalid render resource')
        with Image.open(p) as image:image.load()
    for source in meta['sources']:
        if sha(ROOT/source['path'])!=source['sha256']:raise ValueError('Material source changed')
    if TARGET.exists() and sha(TARGET)!=digest:raise ValueError('Cannot replace different canonical revision')
    spec=importlib.util.spec_from_file_location('_pier_publication_bounds',ROOT/'ferramentas/industrial_gantry_crane/validation.py')
    validator=importlib.util.module_from_spec(spec);spec.loader.exec_module(validator);_,objects=validator.extract(MODEL)
    lo=[min(o['lo'][i] for o in objects.values()) for i in range(3)];hi=[max(o['hi'][i] for o in objects.values()) for i in range(3)]
    meta['measured_export_bounds_z_up']=[lo,hi];guard()
    TARGET.parent.mkdir(parents=True,exist_ok=True);temp=TARGET.with_suffix('.glb.publishing');temp.write_bytes(MODEL.read_bytes())
    if sha(temp)!=digest:raise ValueError('Copy mismatch')
    os.replace(temp,TARGET);temp=TARGET.with_suffix('.asset.json.publishing');temp.write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');os.replace(temp,TARGET.with_suffix('.asset.json'))
    if sha(TARGET)!=digest or read(TARGET.with_suffix('.asset.json'))['sha256']!=digest:raise ValueError('Published pair mismatch')
    record={'asset_id':meta['id'],'sha256':digest,'model':TARGET.relative_to(ROOT).as_posix(),'bounds_z_up':[lo,hi],'bytes':TARGET.stat().st_size}
    (OUT/'publication.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8');print(json.dumps(record))


if __name__=='__main__':main()
