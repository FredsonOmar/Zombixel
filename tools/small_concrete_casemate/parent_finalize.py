"""Independent current staging reconciliation, keeping worker receipts immutable."""
from pathlib import Path
import json,struct,sys
import numpy as np
from PIL import Image
import acceptance as a
ROOT=a.ROOT;SOURCE=a.SOURCE;OUT=a.OUT;RENDER=OUT/'parent-render'
EXE=Path('C:/Program Files/Mixar/mixar.exe')
BUILD=[SOURCE/'build.py',SOURCE/'ownership.json',EXE]
def read(p):return json.loads(p.read_text(encoding='utf8'))
def identity(p):return str(Path(p).resolve()).casefold()
def require(snapshot,paths):
    normalized={identity(k):v for k,v in snapshot.items()}
    for p in paths:
        if normalized.get(identity(p))!=a.sha(p):raise ValueError('Missing/stale dependency '+str(p))
def verify():
    claim=a.guard();model=OUT/'casemate_a.glb';h=a.sha(model);assert a.sha(OUT/'casemate_b.glb')==h
    b=read(OUT/'build-receipt.json');assert len(b['runs'])==2 and b['before']==b['between']==b['after']
    for s in (b['before'],b['between'],b['after']):require(s,BUILD)
    for r,name in zip(b['runs'],('casemate_a.glb','casemate_b.glb')):
        assert r['exit_code']==0 and r['sha256']==h
        cmd=r['command'];assert identity(cmd[0])==identity(EXE) and identity(cmd[6])==identity(SOURCE/'build.py') and cmd[1:6]==['-b','--factory-startup','--python-exit-code','5','--python'] and cmd[7:]==['--',name]
    controls={}
    for label,s in [('empty',{}),('missing_builder',{k:v for k,v in b['after'].items() if identity(k)!=identity(SOURCE/'build.py')})]:
        try:require(s,BUILD)
        except ValueError:controls[label]=True
        else:raise AssertionError('Incomplete recipe accepted')
    g=read(OUT/'parent-geometry.json');assert g['passed'] and g['sha256']==h and not g['errors'] and g['dependencies']==a.dependencies()
    raw,parts,mirrored=a.reader.load(model)
    m={k:v[0][:,:,[0,2,1]]*np.array([1,-1,1]) for k,v in parts.items()}
    volumes=[{'name':'whole_room_void','min':[-1.7,-1.2,.2],'max':[1.7,1.2,2.25]}, {'name':'entry_to_room_center','min':[-.55,0,.2],'max':[.55,1.6,2]}, {'name':'complete_slit','min':[-.85,-1.55,1.18],'max':[.85,-1.1,1.48]}]
    # Explicit conservative subvolumes; compare actual convex meshes, no AABB surrogate.
    clearance=a.clearance(m,volumes);assert all(r['passed'] for r in clearance)
    ground={}
    def datum(mm):
        return abs(float(mm['floor'][:,:,2].min()))<=a.T
    for label,delta in [('whole_raised',.002),('whole_buried',-.002)]:
        ground[label]=not datum({k:t+np.array([0,0,delta]) for k,t in m.items()})
    assert datum(m) and all(ground.values())
    d=json.loads(raw[20:20+struct.unpack_from('<I',raw,12)[0]])
    assert len(d['materials'])==1 and not d.get('images') and not d.get('textures')
    material=d['materials'][0];p=material['pbrMetallicRoughness'];assert material['name']=='Concrete'
    assert np.max(abs(np.array(p['baseColorFactor'])-[.39,.40,.37,1]))<1e-6 and abs(p['roughnessFactor']-.92)<1e-6 and p['metallicFactor']==0
    assert material.get('alphaMode','OPAQUE')=='OPAQUE'
    r=read(RENDER/'render-manifest.json');assert r['source_sha256']==h and r['script_sha256']==a.sha(SOURCE/'parent_render.py') and set(r['views'])=={'whole','opposite','top','detail'}
    v=read(RENDER/'parent-visual-inspection.json');assert v['source_sha256']==h and v['technical_preview_inspected'] is True and v['human_appearance_approved'] is False
    for name,info in r['views'].items():
        path=RENDER/info['file'];assert a.sha(path)==info['sha256']==v['images'][name]
        with Image.open(path) as im:
            im.load();assert im.size==(1100,1100);assert np.ptp(np.asarray(im.convert('RGB')).astype(float))>10
    baseline=read(OUT/'protected-baseline.json');diff=[]
    for rel,digest in baseline.items():
        p=ROOT/rel;actual=a.sha(p) if p.is_file() else None
        if actual!=digest:diff.append(dict(path=rel,baseline_sha256=digest,current_sha256=actual,attribution='Observed only, not restored or attributed'))
    assert a.guard()==claim
    return dict(passed=True,sha256=h,meshes=g['meshes'],triangles=g['triangles'],bytes=len(raw),bounds_z_up=g['bounds_z_up'],interfaces=len(g['interfaces']),distinct_pairs=g['distinct_pairs'],interface_mutations=sum(len(r['cases']) for r in g['interface_controls']),contributing_triangle_removals=sum(len(r['contributing_triangle_removals']) for r in g['interface_controls']),supplemental_clearance=clearance,whole_assembly_ground_controls=ground,recipe_negative_controls=controls,baseline_files=len(baseline),baseline_unchanged=len(baseline)-len(diff),observed_differences=diff,central_stop_present=Path('C:/Projects/regression-automation/state/STOP').exists(),human_appearance_approved=False,engine_integration=False,acceptance_dependencies=a.dependencies(),parent_finalizer_sha256=a.sha(Path(__file__)),render_manifest_sha256=a.sha(RENDER/'render-manifest.json'),visual_receipt_sha256=a.sha(RENDER/'parent-visual-inspection.json'),limitations=v['observations'])
def main():
    result=verify();p=OUT/'parent-completion.json'
    if p.exists():assert read(p)==result,'Existing receipt differs; preserve it'
    else:
        with p.open('x',encoding='utf8') as f:json.dump(result,f,indent=2,allow_nan=False,default=a.encode)
    assert read(p)['passed'] is True
    print(json.dumps({k:result[k] for k in ('passed','sha256','meshes','triangles','bytes','baseline_files','baseline_unchanged')},indent=2))
if __name__=='__main__':main()
