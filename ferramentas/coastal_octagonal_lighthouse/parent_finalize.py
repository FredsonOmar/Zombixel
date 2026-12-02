"""Independent lighthouse staging acceptance; no publication or engine use."""
from pathlib import Path
import json,struct
import numpy as np
from PIL import Image
import acceptance as a
ROOT=a.ROOT;SOURCE=a.SOURCE;OUT=a.OUT;BUILDOUT=OUT/'raw-build';RENDER=OUT/'raw-render-v2'
EXE=Path('C:/Program Files/Mixar/mixar.exe')
BUILD=[SOURCE/'build.py',SOURCE/'ownership.json',EXE]
def read(p):return json.loads(p.read_text(encoding='utf8'))
def identity(p):return str(Path(p).resolve()).casefold()
def require(snapshot,paths):
    normalized={identity(k):v for k,v in snapshot.items()}
    for p in paths:
        if normalized.get(identity(p))!=a.sha(p):raise ValueError('Missing/stale dependency '+str(p))
def verify():
    claim=a.guard();model=BUILDOUT/'lighthouse_a.glb';h=a.sha(model);assert a.sha(BUILDOUT/'lighthouse_b.glb')==h
    b=read(BUILDOUT/'repeatability.json');ss=b['snapshots'];assert len(b['runs'])==2 and b['input_unchanged'] and b['models_identical'] and ss['before']==ss['between']==ss['after']
    for s in ss.values():require(s,BUILD)
    for r,name in zip(b['runs'],('lighthouse_a.glb','lighthouse_b.glb')):
        assert r['exit_code']==0 and r['model_sha256']==h
        cmd=r['command'];assert identity(cmd[0])==identity(EXE) and identity(cmd[6])==identity(SOURCE/'build.py') and cmd[1:6]==['-b','--factory-startup','--python-exit-code','5','--python'] and cmd[7:]==['--',name]
    recipe_controls={}
    for label,s in [('empty',{}),('missing_builder',{k:v for k,v in ss['after'].items() if identity(k)!=identity(SOURCE/'build.py')})]:
        try:require(s,BUILD)
        except ValueError:recipe_controls[label]=True
        else:raise AssertionError('Incomplete recipe accepted')
    g=read(OUT/'parent-geometry.json');assert g['passed'] and g['sha256']==h and not g['errors'] and g['dependencies']==a.dependencies()
    spec=read(SOURCE/'specification.json')
    raw,parts,mirrored=a.reader.load(model)
    m={k:v[0][:,:,[0,2,1]]*np.array([1,-1,1]) for k,v in parts.items()}
    def datum(mm):return abs(float(mm['plinth'][:,:,2].min()))<=a.T
    ground_controls={label:not datum({k:t+np.array([0,0,delta]) for k,t in m.items()}) for label,delta in [('whole_raised_2mm',.002),('whole_buried_2mm',-.002)]}
    assert datum(m) and all(ground_controls.values())
    # Required interface normals are enforced, not only unordered pair identity.
    nominal={k:a.triangles(v['vertices'],v['faces']) for k,v in spec['parts'].items()};jobs=a.nominal_jobs(nominal)
    directional=[]
    for req in spec['required_interfaces']:
        n=np.array(req['normal']);ok=False
        for j in jobs:
            aligned=j['part']==req['part'] and j['support']==req['support'] and n@j['normal']>1-1e-6
            reverse=j['part']==req['support'] and j['support']==req['part'] and -n@j['normal']>1-1e-6
            if aligned or reverse:ok=a.contact(m,j)['passed'];break
        directional.append(dict(**req,passed=ok))
    assert len(directional)==15 and all(r['passed'] for r in directional)
    d=json.loads(raw[20:20+struct.unpack_from('<I',raw,12)[0]])
    expected={'stone':([.31,.32,.29,1],.9),'ivory':([.78,.745,.65,1],.87),'terracotta':([.47,.19,.13,1],.88),'lantern':([.115,.17,.19,1],.78),'trim':([.075,.11,.12,1],.75),'door':([.20,.115,.075,1],.89)}
    materials={m['name']:m for m in d['materials']};assert set(materials)==set(expected) and not d.get('images') and not d.get('textures')
    for name,(color,rough) in expected.items():
        mat=materials[name];p=mat['pbrMetallicRoughness'];assert np.max(abs(np.array(p['baseColorFactor'])-color))<1e-6 and abs(p['roughnessFactor']-rough)<1e-6 and p.get('metallicFactor',1)==0
        assert mat.get('alphaMode','OPAQUE')=='OPAQUE' and not any(mat.get('emissiveFactor',[0,0,0]))
    for mesh in d['meshes']:
        for p in mesh['primitives']:assert d['materials'][p['material']]['name']==spec['parts'][mesh['name']]['material']
    render=read(RENDER/'render-manifest.json');assert render['source_sha256']==h and render['script_sha256']==a.sha(SOURCE/'render.py') and set(render['views'])=={'whole','opposite','top','detail'}
    v=read(RENDER/'parent-visual-inspection.json');assert v['source_sha256']==h and v['technical_preview_inspected'] is True and v['human_appearance_approved'] is False
    for name,info in render['views'].items():
        p=RENDER/info['file'];assert a.sha(p)==info['sha256']==v['images'][name]
        with Image.open(p) as im:
            im.load();assert im.size==(1100,1100);assert np.ptp(np.asarray(im.convert('RGB')).astype(float))>10
    baseline=read(OUT/'protected-baseline.json');diff=[]
    for rel,digest in baseline.items():
        p=ROOT/rel;actual=a.sha(p) if p.is_file() else None
        if actual!=digest:diff.append(dict(path=rel,baseline_sha256=digest,current_sha256=actual,attribution='Observed only, not restored or attributed'))
    assert a.guard()==claim
    return dict(passed=True,sha256=h,meshes=g['meshes'],triangles=g['triangles'],bytes=len(raw),bounds_z_up=g['bounds_z_up'],materials=len(materials),interfaces=len(g['interfaces']),directional_supports=directional,distinct_pairs=g['distinct_pairs'],interface_mutations=sum(len(r['cases']) for r in g['interface_controls']),contributing_triangle_removals=sum(len(r['contributing_triangle_removals']) for r in g['interface_controls']),whole_assembly_ground_controls=ground_controls,recipe_negative_controls=recipe_controls,baseline_files=len(baseline),baseline_unchanged=len(baseline)-len(diff),observed_differences=diff,central_stop_present=Path('C:/Projects/regression-automation/state/STOP').exists(),human_appearance_approved=False,engine_integration=False,acceptance_dependencies=a.dependencies(),parent_finalizer_sha256=a.sha(Path(__file__)),render_manifest_sha256=a.sha(RENDER/'render-manifest.json'),visual_receipt_sha256=a.sha(RENDER/'parent-visual-inspection.json'),limitations=v['observations'])
def main():
    r=verify();p=OUT/'parent-completion.json'
    if p.exists():assert read(p)==r,'Do not overwrite changed receipt'
    else:
        with p.open('x',encoding='utf8') as f:json.dump(r,f,indent=2,allow_nan=False,default=a.encode)
    assert read(p)['passed'] is True
    print(json.dumps({k:r[k] for k in ('passed','sha256','meshes','triangles','bytes','baseline_files','baseline_unchanged')},indent=2))
if __name__=='__main__':main()
