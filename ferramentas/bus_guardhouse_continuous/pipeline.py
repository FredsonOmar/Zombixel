"""Scoped publication/review for this continuous batch, not gameplay runtime.
Model production remains in each item's own namespace. No polling or autostart.
"""
from pathlib import Path
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OWNER='bus-guardhouse-dock-gantry-continuous'
def read(path):return json.loads(path.read_text(encoding='utf-8'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module

def item_for(asset):
    manifest=read(HERE/'manifest.json')
    if manifest['owner']!=OWNER:raise ValueError('Batch ownership changed')
    items=[row for row in manifest['items'] if row['id']==asset]
    if len(items)!=1:raise ValueError('Unknown/duplicate item')
    return items[0]

def guard(item):
    claim=read(ROOT/'ferramentas'/item['id']/'ownership.json')
    if (claim['asset_id'],claim['owner'])!=(item['id'],OWNER) or claim['status'] not in ('reserved','delivered_pending_visual_review'):
        raise ValueError('Foreign or released asset claim')

def paths(item):
    out=ROOT/'output'/item['slug']
    return out,out/'round-a'/item['file'],ROOT/'assets/environment_3d'/item['id']/item['file']

def run_checks(item,model):
    out,_,_=paths(item)
    proc=subprocess.run([sys.executable,str(ROOT/'ferramentas'/item['id']/'test_assets.py'),'--model',str(model)],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    name='canonical-checks' if model.is_relative_to(ROOT/'assets') else 'staging-checks'
    (out/(name+'.stdout.log')).write_bytes(proc.stdout);(out/(name+'.stderr.log')).write_bytes(proc.stderr)
    if proc.returncode:raise RuntimeError(proc.stderr.decode('utf-8',errors='replace')[-3000:]+proc.stdout.decode('utf-8',errors='replace')[-3000:])
    text=proc.stdout.decode('utf-8-sig').strip()
    try:report=json.loads(text)
    except json.JSONDecodeError:report=json.loads(text.splitlines()[-1])
    if report.get('passed') is not True or report.get('sha256')!=sha(model) or report.get('tests',0)<=0:
        raise ValueError('No current-hash positive nonempty test report')
    (out/(name+'.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    return report

def publish(item):
    guard(item);out,model,target=paths(item)
    run_checks(item,model)
    digest=sha(model);meta=read(model.with_suffix('.asset.json'))
    if (meta['id'],meta['owner'],meta['sha256'])!=(item['id'],OWNER,digest):raise ValueError('Sidecar schema/identity mismatch')
    if meta['recipe_sha256']!=sha(ROOT/'ferramentas'/item['id']/'build.py'):raise ValueError('Recipe changed')
    repeat=read(out/'determinism.json')
    if not repeat['identical'] or repeat['round_a']!=digest or repeat['round_b']!=digest:raise ValueError('Unverified repeatability')
    if not repeat.get('dependencies'):raise ValueError('Missing recipe dependency hashes')
    for rel,expected in repeat['dependencies'].items():
        if sha(ROOT/rel)!=expected:raise ValueError('Dependency changed: '+rel)
    renders=read(out/'render-manifest.json')
    if renders['model_sha256']!=digest or sorted(row['view'] for row in renders['images'])!=['detail','front','rear','top']:raise ValueError('Incomplete/duplicate/stale named views')
    if renders['render_script_sha256']!=sha(ROOT/'ferramentas'/item['id']/'render.py'):raise ValueError('Render recipe changed')
    for row in renders['images']:
        p=(ROOT/row['file']).resolve()
        if not p.is_relative_to(out.resolve()) or sha(p)!=row['sha256']:raise ValueError('Invalid render resource')
        with Image.open(p) as image:image.load()
    for source in meta['sources']:
        p=(ROOT/source['path']).resolve()
        if not p.is_relative_to(ROOT.resolve()) or sha(p)!=source['sha256']:raise ValueError('Material provenance changed')
    if target.exists() and sha(target)!=digest:raise ValueError('Refusing different canonical revision')
    v=load('_continuous_export_bounds',ROOT/'ferramentas/industrial_gantry_crane/validation.py')
    reader,objects=v.extract(model)
    if len(reader.doc['meshes'])!=meta['meshes'] or sum(len(o['triangles']) for o in objects.values())!=meta['triangles']:raise ValueError('Geometry inventory mismatch')
    lo=[min(o['lo'][i] for o in objects.values()) for i in range(3)];hi=[max(o['hi'][i] for o in objects.values()) for i in range(3)]
    meta['measured_export_bounds_z_up']=[lo,hi];guard(item)
    target.parent.mkdir(parents=True,exist_ok=True);temp=target.with_suffix('.glb.publishing');temp.write_bytes(model.read_bytes())
    if sha(temp)!=digest:raise ValueError('Publication copy differs')
    os.replace(temp,target);temp=target.with_suffix('.asset.json.publishing');temp.write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');os.replace(temp,target.with_suffix('.asset.json'))
    if sha(target)!=digest or read(target.with_suffix('.asset.json'))['sha256']!=digest:raise ValueError('Published pair differs')
    result={'asset_id':item['id'],'sha256':digest,'model':target.relative_to(ROOT).as_posix(),'bounds_z_up':[lo,hi],'bytes':target.stat().st_size}
    (out/'publication.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    run_checks(item,target)
    print(json.dumps(result))

def review(item):
    guard(item);out,_,target=paths(item)
    adapter=load('_continuous_review_adapter',ROOT/'ferramentas/guardhouse/review.py')
    adapter.OUT=out;adapter.MODEL=target
    def prepare():
        page,runtime,model,meta=adapter.prepare()
        substitutions=[('Guarita de vigilância — avaliação',item['label']+' — avaliação'),('"guardhouse"',json.dumps(item['id'])),('Porta de serviço','Outro lado'),('Cobertura','Topo')]
        for before,after in substitutions:
            if before.encode() not in page:raise ValueError('Shared template changed')
            page=page.replace(before.encode(),after.encode())
        adapter.lifecycle.atomic_write(out/'review.html',page)
        return page,runtime,model,meta
    adapter.lifecycle.OUT=out;adapter.lifecycle.prepare=prepare
    try:adapter.lifecycle.main()
    except Exception:
        import traceback
        out.mkdir(parents=True,exist_ok=True)
        (out/'review-error.txt').write_text(traceback.format_exc(),encoding='utf-8')
        raise

def main():
    if len(sys.argv)!=3 or sys.argv[1] not in ('publish','review','check'):raise ValueError('Usage: pipeline.py publish|review|check asset_id')
    item=item_for(sys.argv[2])
    if sys.argv[1]=='review':review(item)
    elif sys.argv[1]=='publish':publish(item)
    else:print(json.dumps(run_checks(item,paths(item)[2])))

if __name__=='__main__':main()
