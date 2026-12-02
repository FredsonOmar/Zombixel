"""Read-only final gates for this solid three-sawtooth hall exterior."""
from pathlib import Path
import json,struct
import numpy as np
from PIL import Image
import acceptance as a
ROOT,SOURCE,OUT=a.ROOT,a.SOURCE,a.OUT
BUILDOUT=OUT/'raw-build';RENDER=OUT/'renders/capture-02'
EXE=Path('C:/Program Files/Mixar/mixar.exe')
EXPORTER=Path('C:/Program Files/Mixar/5.2/scripts/addons_core/io_scene_gltf2')
def read(p):return json.loads(p.read_text(encoding='utf8'))
def identity(p):
    p=Path(p)
    return str((p if p.is_absolute() else ROOT/p).resolve()).casefold()
def build_files():
    files=sorted(EXPORTER.rglob('*.py'));assert files
    return [SOURCE/'build.py',SOURCE/'run_pair.py',SOURCE/'specification.json',SOURCE/'ownership.json',EXE,*files]
def require(snapshot):
    normalized={identity(k):v for k,v in snapshot.items()}
    for p in build_files():
        if normalized.get(identity(p))!=a.sha(p):raise ValueError('Missing/stale build input: '+str(p))
def verify():
    claim=a.guard();model=BUILDOUT/'hall_a.glb';h=a.sha(model)
    assert a.sha(BUILDOUT/'hall_b.glb')==h
    pair=read(BUILDOUT/'pair-receipt.json');snapshots=pair['snapshots']
    assert len(snapshots)==3 and snapshots[0]==snapshots[1]==snapshots[2] and pair['identical'] and pair['dependencies_unchanged']
    assert pair['model_sha256']==[h,h] and pair['external_sources']==[] and len(pair['runs'])==2
    for s in snapshots:require(s)
    for r,name in zip(pair['runs'],('hall_a.glb','hall_b.glb')):
        cmd=r['command'];assert r['exit_code']==0 and identity(cmd[0])==identity(EXE) and cmd[1:6]==['-b','--factory-startup','--python-exit-code','5','--python']
        assert identity(cmd[6])==identity(SOURCE/'build.py') and cmd[7]=='--' and identity(cmd[8])==identity(BUILDOUT/name) and len(cmd)==9
        assert a.sha(Path(r['log']))==r['log_sha256']
    recipe_controls={}
    for label,removed in [('empty',None),('missing_builder',SOURCE/'build.py'),('missing_exporter_source',build_files()[-1])]:
        s={} if removed is None else {k:v for k,v in snapshots[0].items() if identity(k)!=identity(removed)}
        try:require(s)
        except ValueError:recipe_controls[label]=True
        else:raise AssertionError('Missing recipe accepted')
    spec=read(SOURCE/'specification.json')
    builder=(SOURCE/'build.py').read_text(encoding='utf8')
    assert 'specification.json' not in builder and 'acceptance' not in builder
    g=read(OUT/'parent-geometry.json');assert g['passed'] is True and not g['errors'] and g['sha256']==h and g['dependencies']==a.dependencies()
    assert len(g['directional_supports'])==9 and all(r['passed'] for r in g['directional_supports'])
    assert all(g['whole_assembly_ground_controls'].values()) and not g['opening_volumes']
    raw,parts,mirrored=a.reader.load(model);assert not mirrored
    actual={k:v[0][:,:,[0,2,1]]*np.array([1,-1,1]) for k,v in parts.items()}
    independent={k:a.triangles(v['vertices'],v['faces']) for k,v in spec['parts'].items()}
    shape_controls={}
    for name,t in actual.items():
        expected=independent[name]
        cases={}
        for label,changed in [('translated_2mm',t+[.002,0,0]),('inverted',t[:,[0,2,1]]),('triangle_removed',t[1:])]:
            try:valid=a.surface_proof(changed,expected)['passed']
            except ValueError:valid=False
            cases[label]=not valid
        assert all(cases.values()),name
        shape_controls[name]=cases
    roof_names={name for name in actual if name.startswith('shed_')}
    assert roof_names=={'shed_1','shed_2','shed_3'}
    profiles=[]
    for index in range(1,4):
        start=-3+2*(index-1);end=start+2
        expected_vertices=np.array([[x,y,z] for x in (-4.,4.) for y,z in ((start,3.2),(end,3.2),(end,4.2))])
        vertices=np.unique(actual['shed_'+str(index)].reshape(-1,3),axis=0)
        delta=max(np.min(np.linalg.norm(vertices[:,None]-expected_vertices[None,:],axis=2),axis=1).max(),np.min(np.linalg.norm(expected_vertices[:,None]-vertices[None,:],axis=2),axis=1).max())
        assert len(vertices)==6 and delta<=a.T
        profiles.append(dict(name='shed_'+str(index),start_y_m=start,end_y_m=end,low_z_m=3.2,high_z_m=4.2,passed=True))
    free_regions=[dict(name='panel_gap_'+str(index),min=[-3.4,-3+2*index+.001,3.23],max=[3.4,-3+2*index+.029,3.58]) for index in (1,2)]
    panel_clearance=a.clearance(actual,free_regions);assert all(r['passed'] for r in panel_clearance)
    doc=json.loads(raw[20:20+struct.unpack_from('<I',raw,12)[0]])
    mats={m['name']:m for m in doc['materials']};assert set(mats)==set(spec['materials']) and not doc.get('images') and not doc.get('textures')
    for name,e in spec['materials'].items():
        m=mats[name];p=m['pbrMetallicRoughness']
        assert np.max(abs(np.array(p['baseColorFactor'])-e['baseColorLinear']))<1e-6 and abs(p.get('metallicFactor',1)-e['metallic'])<1e-6 and abs(p.get('roughnessFactor',1)-e['roughness'])<1e-6
        assert m.get('alphaMode','OPAQUE')=='OPAQUE' and not any(m.get('emissiveFactor',[0,0,0]))
    for node in doc['nodes']:
        if 'mesh' not in node:continue
        for p in doc['meshes'][node['mesh']]['primitives']:
            assert set(p['attributes'])=={'POSITION','NORMAL'} and doc['materials'][p['material']]['name']==spec['parts'][node['name']]['material']
    manifest=read(RENDER/'manifest.json');visual=read(RENDER/'parent-visual-inspection.json')
    assert manifest['model_sha256']==h and identity(manifest['model'])==identity(model) and manifest['script_sha256']==a.sha(SOURCE/'render.py')
    assert set(manifest['images'])=={'whole','opposite','top','roof_oblique'} and manifest['imported_mesh_objects']==10
    execution=manifest['execution'];assert execution['exit_code']==0 and a.sha(RENDER/execution['log'])==execution['log_sha256'] and a.sha(RENDER/execution['worker_receipt'])==execution['worker_receipt_sha256']
    assert visual['source_sha256']==h and visual['reviewer_role']=='parent_independent_pixel_review' and visual['technical_preview_inspected'] is True and visual['human_appearance_approved'] is False
    for name,i in manifest['images'].items():
        p=RENDER/i['file'];assert a.sha(p)==i['sha256']==visual['images'][name]
        with Image.open(p) as image:
            image.load();assert image.size==(1100,1100) and np.ptp(np.asarray(image.convert('RGB')).astype(float))>10
    baseline=read(OUT/'protected-baseline.json');diff=[]
    for rel,digest in baseline.items():
        p=ROOT/rel;actual_hash=a.sha(p) if p.is_file() else None
        if actual_hash!=digest:diff.append(dict(path=rel,baseline_sha256=digest,current_sha256=actual_hash,attribution='Observed only, not restored or assigned to a writer'))
    assert a.guard()==claim
    return dict(passed=True,sha256=h,meshes=g['meshes'],triangles=g['triangles'],bytes=len(raw),materials=len(mats),bounds_z_up=g['bounds_z_up'],interfaces=len(g['interfaces']),distinct_pairs=g['distinct_pairs'],interface_mutations=sum(len(r['cases']) for r in g['interface_controls']),contributing_triangle_removals=sum(len(r['contributing_triangle_removals']) for r in g['interface_controls']),directional_supports=g['directional_supports'],roof_profiles=profiles,panel_clearance=panel_clearance,shape_negative_controls=shape_controls,shape_mutations=sum(map(len,shape_controls.values())),nominal_scope='Separate nominal specification not consumed by builder; complete convex wedges, body, foundation and opaque panels are verified independently; three roof bases supported by the body and no promised interior.',recipe_negative_controls=recipe_controls,required_build_dependencies=len(build_files()),sources=[],acceptance_dependencies=a.dependencies(),parent_finalizer_sha256=a.sha(Path(__file__)),baseline_files=len(baseline),baseline_unchanged=len(baseline)-len(diff),observed_differences=diff,central_stop_present=Path('C:/Projects/regression-automation/state/STOP').exists(),human_appearance_approved=False,engine_integration=False,build_receipt_sha256=a.sha(BUILDOUT/'pair-receipt.json'),render_manifest_sha256=a.sha(RENDER/'manifest.json'),visual_receipt_sha256=a.sha(RENDER/'parent-visual-inspection.json'),limitations=visual['observations'])
def main():
    r=verify();p=OUT/'parent-completion.json'
    if p.exists():assert read(p)==r,'Do not overwrite changed receipt'
    else:
        with p.open('x',encoding='utf8') as f:json.dump(r,f,indent=2,ensure_ascii=False,allow_nan=False,default=a.encode)
    print(json.dumps({k:r[k] for k in ('passed','sha256','meshes','triangles','bytes','interfaces','shape_mutations','baseline_files','baseline_unchanged')},indent=2))
if __name__=='__main__':main()
