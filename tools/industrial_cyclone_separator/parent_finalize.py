"""Independent final gates for the cyclone v2; no engine launch or publication."""
from pathlib import Path
from collections import Counter
import json,struct
import numpy as np
from PIL import Image
import acceptance as a
ROOT,SOURCE,OUT=a.ROOT,a.SOURCE,a.OUT
BUILDOUT=OUT/'raw-build-v2'
RENDER=OUT/'renders/revision3'
EXE=Path('C:/Program Files/Mixar/mixar.exe')
EXPORTER=Path('C:/Program Files/Mixar/5.2/scripts/addons_core/io_scene_gltf2')

def read(p):return json.loads(p.read_text(encoding='utf8'))
def identity(p):
    p=Path(p)
    return str((p if p.is_absolute() else ROOT/p).resolve()).casefold()
def required_build_files():
    files=sorted(EXPORTER.rglob('*.py'));assert files,'Missing exporter'
    return [SOURCE/'build.py',SOURCE/'run_pair.py',SOURCE/'specification-v2.json',SOURCE/'ownership.json',EXE,*files]
def require(snapshot):
    normalized={identity(k):v for k,v in snapshot.items()}
    for p in required_build_files():
        if normalized.get(identity(p))!=a.sha(p):raise ValueError('Missing/stale build dependency: '+str(p))
def document(raw):return json.loads(raw[20:20+struct.unpack_from('<I',raw,12)[0]])
def triangle_records(part):
    triangles,normals=part
    return Counter(tuple(np.concatenate([t,n],axis=1).flatten()) for t,n in zip(triangles,normals))
def verify():
    claim=a.guard();model=BUILDOUT/'cyclone_a.glb';h=a.sha(model);assert a.sha(BUILDOUT/'cyclone_b.glb')==h
    pair=read(BUILDOUT/'pair-receipt.json');snapshots=pair['snapshots']
    assert len(snapshots)==3 and snapshots[0]==snapshots[1]==snapshots[2]
    assert pair['identical'] and pair['dependencies_unchanged'] and pair['model_sha256']==[h,h]
    for s in snapshots:require(s)
    assert len(pair['runs'])==2
    for run,name in zip(pair['runs'],('cyclone_a.glb','cyclone_b.glb')):
        cmd=run['command'];assert run['exit_code']==0 and identity(cmd[0])==identity(EXE)
        assert cmd[1:6]==['-b','--factory-startup','--python-exit-code','5','--python'] and identity(cmd[6])==identity(SOURCE/'build.py')
        assert cmd[7]=='--' and identity(cmd[8])==identity(BUILDOUT/name) and len(cmd)==9
        assert a.sha(Path(run['log']))==run['log_sha256']
    controls={};sample_exporter=required_build_files()[-1]
    for label,removed in [('empty',None),('missing_builder',SOURCE/'build.py'),('missing_exporter_source',sample_exporter)]:
        s={} if removed is None else {k:v for k,v in snapshots[0].items() if identity(k)!=identity(removed)}
        try:require(s)
        except ValueError:controls[label]=True
        else:raise AssertionError('Incomplete recipe accepted')
    g=read(OUT/'parent-geometry-v2.json');assert g['passed'] is True and not g['errors'] and g['sha256']==h and g['dependencies']==a.dependencies()
    assert len(g['directional_supports'])==10 and all(r['passed'] for r in g['directional_supports'])
    assert all(g['whole_assembly_ground_controls'].values()) and not g['opening_volumes']
    spec=read(SOURCE/'specification-v2.json');raw,parts,mirrored=a.reader.load(model);assert not mirrored
    oldraw,oldparts,_=a.reader.load(OUT/'raw-build/cyclone_a.glb')
    assert set(parts)==set(oldparts)==set(spec['parts'])
    same=[];removed=added=0
    for name in parts:
        current,old=triangle_records(parts[name]),triangle_records(oldparts[name])
        if name!='inlet':assert current==old,'Unrelated surface changed: '+name;same.append(name)
        else:
            removed=sum((old-current).values());added=sum((current-old).values())
            assert removed>0 and added>0
    doc,olddoc=document(raw),document(oldraw)
    mats={m['name']:m for m in doc['materials']};oldmats={m['name']:m for m in olddoc['materials']}
    assert mats==oldmats and set(mats)==set(spec['materials']) and not doc.get('images') and not doc.get('textures')
    for name,expected in spec['materials'].items():
        mat=mats[name];pbr=mat['pbrMetallicRoughness']
        assert np.max(abs(np.array(pbr['baseColorFactor'])-expected['baseColorLinear']))<1e-6
        assert abs(pbr.get('metallicFactor',1)-expected['metallic'])<1e-6 and abs(pbr.get('roughnessFactor',1)-expected['roughness'])<1e-6
        assert mat.get('alphaMode','OPAQUE')=='OPAQUE' and not any(mat.get('emissiveFactor',[0,0,0]))
    for node in doc['nodes']:
        if 'mesh' not in node:continue
        for primitive in doc['meshes'][node['mesh']]['primitives']:
            assert set(primitive['attributes'])=={'POSITION','NORMAL'}
            assert doc['materials'][primitive['material']]['name']==spec['parts'][node['name']]['material']
    inlet=parts['inlet'][0][:,:,[0,2,1]]*np.array([1,-1,1]);bounds=[inlet.reshape(-1,3).min(0),inlet.reshape(-1,3).max(0)]
    contract=spec['tangential_inlet_contract'];assert np.max(abs(np.array(bounds)-contract['nominal_bounds']))<=a.T
    extent=bounds[1]-bounds[0];axis=np.array(contract['long_axis_source']);normal=np.array(contract['body_attachment_outward_normal'])
    assert axis@normal==0 and np.argmax(extent[:2])==1 and extent[1]>4*extent[0]
    red=read(OUT/'parent-tangential-baseline-red.json');assert red['passed'] is False and red['nominal_surface_proofs']['inlet']['passed'] is False
    manifest=read(RENDER/'manifest.json');assert manifest['model_sha256']==h and identity(manifest['model'])==identity(model) and manifest['script_sha256']==a.sha(SOURCE/'render.py')
    assert set(manifest['images'])=={'whole','opposite','top','detail'} and manifest['imported_mesh_objects']==11
    visual=read(RENDER/'parent-visual-inspection.json');assert visual['source_sha256']==h and visual['reviewer_role']=='parent_independent_pixel_review' and visual['technical_preview_inspected'] is True and visual['human_appearance_approved'] is False
    for name,info in manifest['images'].items():
        p=RENDER/info['file'];assert a.sha(p)==info['sha256']==visual['images'][name]
        with Image.open(p) as image:
            image.load();assert image.size==(1100,1100) and np.ptp(np.asarray(image.convert('RGB')).astype(float))>10
    baseline=read(OUT/'protected-baseline.json');diff=[]
    for rel,digest in baseline.items():
        p=ROOT/rel;actual=a.sha(p) if p.is_file() else None
        if actual!=digest:diff.append(dict(path=rel,baseline_sha256=digest,current_sha256=actual,attribution='Observed only; no restoration or writer attribution'))
    assert a.guard()==claim
    return dict(passed=True,sha256=h,meshes=g['meshes'],triangles=g['triangles'],bytes=len(raw),materials=len(mats),bounds_z_up=g['bounds_z_up'],interfaces=len(g['interfaces']),distinct_pairs=g['distinct_pairs'],interface_mutations=sum(len(r['cases']) for r in g['interface_controls']),contributing_triangle_removals=sum(len(r['contributing_triangle_removals']) for r in g['interface_controls']),directional_supports=g['directional_supports'],tangential_inlet=dict(passed=True,bounds_z_up=bounds,extent_z_up=extent,scope=contract['scope']),preservation=dict(unchanged_parts=same,changed_part='inlet',removed_oriented_triangles=removed,added_oriented_triangles=added,all_materials_exact=True,historical_model_sha256=a.sha(OUT/'raw-build/cyclone_a.glb')),recipe_negative_controls=controls,required_build_dependency_count=len(required_build_files()),baseline_files=len(baseline),baseline_unchanged=len(baseline)-len(diff),observed_differences=diff,central_stop_present=Path('C:/Projects/regression-automation/state/STOP').exists(),sources=[],human_appearance_approved=False,engine_integration=False,acceptance_dependencies=a.dependencies(),parent_finalizer_sha256=a.sha(Path(__file__)),build_receipt_sha256=a.sha(BUILDOUT/'pair-receipt.json'),render_manifest_sha256=a.sha(RENDER/'manifest.json'),visual_receipt_sha256=a.sha(RENDER/'parent-visual-inspection.json'),limitations=visual['observations'])
def main():
    result=verify();p=OUT/'parent-completion.json'
    if p.exists():assert read(p)==result,'Do not overwrite changed receipt'
    else:
        with p.open('x',encoding='utf8') as f:json.dump(result,f,indent=2,ensure_ascii=False,allow_nan=False,default=a.encode)
    print(json.dumps({k:result[k] for k in ('passed','sha256','meshes','triangles','bytes','interfaces','baseline_files','baseline_unchanged')},indent=2))
if __name__=='__main__':main()
