"""Reconcile rev02 only; the root rev01 failure remains historical, unmodified."""
from pathlib import Path
import json,struct,sys
from PIL import Image
import numpy as np
import acceptance as a
ROOT=a.ROOT;OUT=a.OUT/'rev02';SOURCE=a.SOURCE
EXE=Path('C:/Program Files/Mixar/mixar.exe')
BUILD=[SOURCE/'build.py',SOURCE/'ownership.json',EXE]
def read(p):return json.loads(p.read_text(encoding='utf8'))
def identity(p):return str(Path(p).resolve()).casefold()
def require(snapshot,paths):
    normalized={identity(k):v for k,v in snapshot.items()}
    for p in paths:
        if normalized.get(identity(p))!=a.sha(p):raise ValueError('Missing/stale dependency '+str(p))
def verify():
    claim=a.guard();x=OUT/'tent_a.glb';y=OUT/'tent_b.glb';h=a.sha(x)
    assert h==a.sha(y)
    b=read(OUT/'build-receipt.json');assert b['equal'] and b['sha256_a']==b['sha256_b']==h and len(b['runs'])==2
    snapshots=[b['before'],*[r['dependencies'] for r in b['runs']],b['after']]
    assert all(s==snapshots[0] for s in snapshots)
    for s in snapshots:require(s,BUILD)
    for r,name in zip(b['runs'],('tent_a.glb','tent_b.glb')):
        assert r['exit']==0 and r['command']==[str(EXE).replace('/','\\'),'-b','--factory-startup','--python-exit-code','5','--python',str(SOURCE/'build.py'),'--',name]
    negative={}
    for label,s in [('empty',{}),('missing_builder',{k:v for k,v in b['before'].items() if identity(k)!=identity(SOURCE/'build.py')})]:
        try:require(s,BUILD)
        except ValueError:negative[label]=True
        else:raise AssertionError('Incomplete recipe accepted')
    g=read(OUT/'acceptance-parent.json');assert g['passed'] and g['sha256']==h and not g['errors']
    assert g['dependencies']==a.dependencies()
    data=x.read_bytes();n=struct.unpack_from('<I',data,12)[0];d=json.loads(data[20:20+n]);assert not d.get('images') and not d.get('textures')
    spec=read(SOURCE/'specification.json');materials={m['name']:m for m in d['materials']}
    expected={'warm matte canvas':([.48,.36,.235,1],.92),'dark frame':([.105,.068,.035,1],.86),'dark groundsheet':([.105,.11,.09,1],.94)}
    assert set(materials)==set(expected)
    for name,(color,rough) in expected.items():
        m=materials[name];p=m['pbrMetallicRoughness']
        assert np.max(abs(np.array(p['baseColorFactor'])-color))<1e-6 and abs(p['roughnessFactor']-rough)<1e-6 and p['metallicFactor']==0
        assert m.get('alphaMode','OPAQUE')=='OPAQUE' and not any('Texture' in k for k in p)
    for m in d['meshes']:
        assert m['name'] in spec['parts']
        for p in m['primitives']:
            assert d['materials'][p['material']]['name']==spec['parts'][m['name']]['material']
    render=read(OUT/'render-manifest.json');assert render['source_sha256']==h and render['script_sha256']==a.sha(SOURCE/'render.py')
    assert set(render['views'])=={'whole','opposite','top','detail'}
    visual=read(OUT/'parent-visual-inspection.json');assert visual['source_sha256']==h and visual['technical_preview_inspected'] is True and visual['human_appearance_approved'] is False
    for name,v in render['views'].items():
        p=OUT/v['file'];assert v['source_sha256']==h and a.sha(p)==v['sha256']==visual['images'][name]
        with Image.open(p) as im:
            im.load();assert im.size==(1100,1100);px=np.asarray(im.convert('RGB'));assert np.ptp(px.astype(float))>10
    baseline=read(a.OUT/'protected-baseline.json');diff=[]
    for rel,digest in baseline.items():
        p=ROOT/rel;current=a.sha(p) if p.is_file() else None
        if current!=digest:diff.append(dict(path=rel,baseline_sha256=digest,current_sha256=current,attribution='Observed only; author not established; never restored'))
    assert a.guard()==claim
    return dict(passed=True,sha256=h,meshes=g['meshes'],triangles=g['triangles'],bytes=len(data),bounds_z_up=g['bounds_z_up'],interfaces=len(g['interfaces']),interface_mutations=sum(len(c['cases']) for c in g['interface_controls']),contributing_triangle_removals=sum(len(c['contributing_triangle_removals']) for c in g['interface_controls']),opening_volume_count=len(g['opening_volumes']),recipe_negative_controls=negative,baseline_files=len(baseline),baseline_unchanged=len(baseline)-len(diff),observed_differences=diff,human_appearance_approved=False,engine_integration=False,central_stop_present=Path('C:/Projects/regression-automation/state/STOP').exists(),artifact_hashes={p.name:a.sha(p) for p in [x,y,OUT/'acceptance-parent.json',OUT/'build-receipt.json',OUT/'render-manifest.json',OUT/'parent-visual-inspection.json']},acceptance_dependencies=a.dependencies(),finalizer_sha256=a.sha(Path(__file__)),scope='Offline resource/convex geometry/planar interfaces/render acceptance only; browser/publication are separate gates.',limitations=visual['observations'])
def main():
    report=OUT/'completion-report.json'
    r=verify();text=json.dumps(r,indent=2,allow_nan=False)
    if report.exists():
        assert read(report)==r,'Do not replace changed acceptance history'
    else:
        with report.open('x',encoding='utf8') as f:f.write(text)
    assert read(report)['passed'] is True
    print(json.dumps({k:r[k] for k in ('passed','sha256','meshes','triangles','baseline_files','baseline_unchanged')},indent=2))
if __name__=='__main__':main()
