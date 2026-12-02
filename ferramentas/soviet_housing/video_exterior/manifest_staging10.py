import hashlib,json,struct,pathlib
from PIL import Image
root=pathlib.Path(__file__).resolve().parents[3]
out=root/'output/soviet-housing-video-exterior/review-10'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p): return str(p.relative_to(root)).replace('\\','/')
models=[]
for p in sorted((out/'candidate').glob('*.glb')):
 data=p.read_bytes(); n=struct.unpack_from('<I',data,12)[0]; j=json.loads(data[20:20+n]); triangles=sum((j['accessors'][pr['indices']]['count'] if 'indices' in pr else j['accessors'][pr['attributes']['POSITION']]['count'])//3 for m in j['meshes'] for pr in m['primitives'] if pr.get('mode',4)==4)
 models.append({'path':rel(p),'sha256':sha(p),'bytes':len(data),'meshes':len(j['meshes']),'triangles':triangles,'images':len(j.get('images',[]))})
assert len(models)==2
images=[]
for p in sorted((out/'final').glob('*.png')):
 with Image.open(p) as im: im.load(); size=im.size
 images.append({'path':rel(p),'sha256':sha(p),'size':size})
assert len(images)==10
boards=[]
for name in ['antes09-depois10.jpg','referencia-modelo-final10.jpg','dez-vistas-final10.jpg','detalhe-janelas10.jpg']:
 p=out/name
 with Image.open(p) as im: im.load(); size=im.size
 boards.append({'path':rel(p),'sha256':sha(p),'size':size})
sources=[root/'ferramentas/soviet_housing/video_exterior'/x for x in ['build.py','macro_fields.py','test_independent10.py','capture_final10.py','boards_review10.py','determinism10.py']]+[root/'ferramentas/soviet_housing'/x for x in ['build.py','materials.py','render.py','rooftop.py']]+[out/'flanking-ratios10.json']
preservation=json.loads((out/'determinism-preservation10.json').read_text())
assert preservation['identical'] and preservation['snapshot_all_valid']
log=(out/'test_independent10.log').read_text(); assert 'Ran 14 tests' in log and '\nOK' in log
m={'status':'staging; sem aprovacao estetica, importacao ou integracao','models':models,'renders':images,'boards':boards,'source_hashes':{rel(p):sha(p) for p in sources},'test_log':rel(out/'test_independent10.log'),'test_log_sha256':sha(out/'test_independent10.log'),'tests_executed':14,'determinism_preservation_report':rel(out/'determinism-preservation10.json'),'determinism_preservation_sha256':sha(out/'determinism-preservation10.json'),'render_manifest':rel(out/'final/manifest.json'),'render_manifest_sha256':sha(out/'final/manifest.json'),'limitations':'Geometria amostrada; determinismo um rebuild local. Medicoes quadro03 sao estimativas; andares superiores extrapolados. Sem Godot por STOP.'}
p=out/'final-review-10-staging.json'; p.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf-8'); print(p); print(json.dumps(models,indent=2))
