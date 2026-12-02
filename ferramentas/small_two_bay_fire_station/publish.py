"""First exclusive publication of two-bay fire station after current parent acceptance."""
import json,os
from pathlib import Path
import acceptance as a
import parent_finalize as finalize

def main():
    claim=a.guard();r=finalize.verify();assert r['passed']
    model=a.ROOT/claim['model'];meta=model.with_suffix('.asset.json');source=finalize.BUILDOUT/'fire_station_a.glb'
    assert model.parent.parent.resolve()==(a.ROOT/'assets/environment_3d').resolve() and not model.parent.is_symlink()
    if model.exists() or meta.exists():raise FileExistsError('Existing canonical model/metadata; do not overwrite')
    m=dict(id=claim['id'],label=claim['label'],sha256=r['sha256'],meshes=r['meshes'],triangles=r['triangles'],bytes=r['bytes'],bounds_source_z_up=r['bounds_z_up'],scope=claim['scope'],human_appearance_approved=False,engine_integration=False,method='Original local Mixar/bpy script-authored geometry, no external generation',sources=[],materials='Six analytic matte masonry/foundation/roof/bay-door/dark-panel/personnel-door PBR roles; no image maps',evidence={'completion':'output/small-two-bay-fire-station/parent-completion.json','completion_sha256':a.sha(finalize.OUT/'parent-completion.json'),'acceptance_sha256':a.sha(finalize.OUT/'parent-geometry.json'),'publisher_sha256':a.sha(Path(__file__))},limitations=r['limitations'])
    model.parent.mkdir(exist_ok=True)
    pending=model.with_suffix('.glb.pending');sidecar=meta.with_suffix('.json.pending')
    with pending.open('xb') as f:f.write(source.read_bytes());f.flush();os.fsync(f.fileno())
    with sidecar.open('x',encoding='utf8') as f:json.dump(m,f,indent=2,ensure_ascii=False,allow_nan=False);f.flush();os.fsync(f.fileno())
    assert a.sha(pending)==r['sha256'] and a.guard()==claim
    pending.rename(model)
    try:sidecar.rename(meta)
    except Exception:
        if a.sha(model)==r['sha256']:model.rename(pending)
        raise
    assert a.sha(model)==r['sha256'] and json.loads(meta.read_text(encoding='utf8'))==m
    result=dict(passed=True,model=claim['model'],sha256=r['sha256'],publication='Exclusive first publication; exception rollback, not crash-atomic pair')
    with (finalize.OUT/'publication.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2)
    print(json.dumps(result))
if __name__=='__main__':main()