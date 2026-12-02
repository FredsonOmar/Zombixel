"""One bounded recovery of the first partially prepared frame fixture."""
import datetime
import importlib.util
import json
import os
from pathlib import Path

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('profile_builder12',HERE/'prepare_profiles12.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
out=m.OUT;project=out/'project'
owner=json.loads((out/'ownership.json').read_text(encoding='utf8'))
assert owner['owner']=='commercial-frame-profiles12-20261118'
assert not (out/'preparation.json').exists()
pin=json.loads((m.OLD/'viewer-pin.json').read_text(encoding='utf8'))
assert {p.name for p in project.iterdir()}==set(pin['source_files'])
for name,h in pin['source_files'].items():
    assert m.sha(m.OLD/'project'/name)==h
    if name=='project.godot':
        expected=(m.OLD/'project'/name).read_text(encoding='utf8').replace('acabamento de referencia 11','perfis detalhados 12').replace('commercial-office-inspection11','commercial-office-inspection12')
        assert (project/name).read_text(encoding='utf8')==expected
    else:assert m.sha(project/name)==h
    if Path(name).suffix in ['.png','.glb']:assert os.path.samefile(project/name,m.OLD/'project'/name)
for name in ['controller.py','launch.py','parallel-permission.json']:assert m.sha(out/name)==m.sha(m.OLD/name)
raw,manifest=m.build_profiles(m.OLD/'project/model.glb')
with (project/'frame_profiles12.glb').open('xb') as f:f.write(raw)
profiles={'source_model':str(m.OLD/'project/model.glb'),'source_model_sha256':pin['source_files']['model.glb'],'profile_model_sha256':m.sha(project/'frame_profiles12.glb'),'variants':manifest,'unique_boxes':sum(x['box_count'] for x in manifest),'triangles':sum(x['triangles'] for x in manifest),'owner':owner}
with (project/'profile_manifest.json').open('x',encoding='utf8') as f:json.dump(profiles,f,ensure_ascii=False,indent=2)
protected=json.loads((m.OLD/'preparation.json').read_text(encoding='utf8'))['protected']
protected.update({str(m.OLD/'project'/n):h for n,h in pin['source_files'].items()})
for name in ['prepare_profiles12.py','recover_profiles12.py']:protected[str(HERE/name)]=m.sha(HERE/name)
with (out/'preparation.json').open('x',encoding='utf8') as f:json.dump({'protected':protected,'owner':owner,'profiles_sha256':profiles['profile_model_sha256'],'bounded_recovery':{'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'predecessor':'preparation-failed-first','existing_files_hash_verified':True,'geometry_grouping':'24 vertices per source box, every indexed triangle assigned and exactly 12 triangles plus closed surface area validated per box'}},f,ensure_ascii=False,indent=2)
d,b=m.unpack_glb(project/'frame_profiles12.glb')
for a in range(len(d['accessors'])):assert m.np.isfinite(m.accessor(d,b,a)).all()
print(json.dumps({'prepared':str(out),'variants':len(manifest),'source_members':profiles['unique_boxes'],'new_unique_triangles':profiles['triangles'],'protected':len(protected),'native_launches':0},indent=2))
