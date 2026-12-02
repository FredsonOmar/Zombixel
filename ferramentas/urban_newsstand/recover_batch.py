"""Read-only reconciliation of existing canonical/staged batch artifacts."""
from pathlib import Path
import hashlib
import importlib.util
import json
import subprocess
import sys
from PIL import Image

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output/urban-newsstand'
SCOPE=json.loads((Path(__file__).parent/'continuous-batch.json').read_text(encoding='utf8'))
spec=importlib.util.spec_from_file_location('recovery_audit',ROOT/'ferramentas/neighborhood_garage_row/audit_export.py')
audit_module=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit_module)
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
rows=[]
for item in SCOPE['items']:
    tool=ROOT/'ferramentas'/item['id'];output=ROOT/'output'/item['output'];stage=output/'staging'
    claim=json.loads((tool/'ownership.json').read_text(encoding='utf8'))
    assert claim['owner']==SCOPE['owner'] and claim['token']==item['token']
    canonical=ROOT/'assets/environment_3d'/item['id']/item['model_file']
    candidate=stage/('build2.glb' if item['id']=='urban_newsstand' else 'final-b.glb')
    other=stage/('build1.glb' if item['id']=='urban_newsstand' else 'final-a.glb')
    assert sha(candidate)==sha(other)
    audit=audit_module.audit(candidate)
    assert audit['passed'],audit
    if canonical.exists():assert sha(canonical)==sha(candidate)
    manifest=json.loads((stage/'render-manifest.json').read_text(encoding='utf8'))
    assert manifest['model_sha256']==sha(candidate)
    assert manifest['script_sha256']==sha(tool/'render.py')
    assert {r['view'] for r in manifest['images']}=={'hero','reverse','roof','detail'}
    for image in manifest['images']:
        path=ROOT/image['file'];assert sha(path)==image['sha256']
        with Image.open(path) as raster:raster.load()
    with Image.open(stage/'board.png') as board:board.load()
    checked=canonical if canonical.exists() else candidate
    result=subprocess.run([sys.executable,'-B',str(tool/'test_geometry.py'),str(checked)],cwd=ROOT,text=True,encoding='utf8',errors='replace',stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    (output/'recovery-geometry.log').write_text(result.stdout,encoding='utf8')
    assert result.returncode==0,result.stdout
    rows.append({'id':item['id'],'canonical_exists':canonical.exists(),'candidate':candidate.relative_to(ROOT).as_posix(),
                 'sha256':sha(candidate),'bytes':candidate.stat().st_size,'meshes':audit['glb']['statistics']['meshes'],
                 'triangles':audit['glb']['statistics']['triangles'],'images':audit['glb']['statistics']['decoded_images'],
                 'world_bounds':audit['scene_geometry'],'render_manifest':manifest,'geometry_exit':result.returncode})
(OUT/'recovery-state.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps([{k:v for k,v in r.items() if k not in ('render_manifest','world_bounds')} for r in rows],indent=2))
