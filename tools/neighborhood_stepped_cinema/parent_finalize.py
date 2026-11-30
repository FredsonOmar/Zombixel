"""Read-only final gates for this solid stepped cinema exterior."""
from pathlib import Path
import ast,json,struct
import numpy as np
from PIL import Image
import acceptance as a
ROOT,SOURCE,OUT=a.ROOT,a.SOURCE,a.OUT
BUILDOUT=OUT/'raw-build';RENDER=OUT/'render-raw-01'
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
    claim=a.guard();model=BUILDOUT/'cinema_a.glb';h=a.sha(model)
    assert a.sha(BUILDOUT/'cinema_b.glb')==h
    pair=read(BUILDOUT/'pair-receipt.json');snapshots=pair['snapshots']
    assert len(snapshots)==3 and snapshots[0]==snapshots[1]==snapshots[2] and pair['identical'] and pair['dependencies_unchanged']
    assert pair['model_sha256']==[h,h] and pair['external_sources']==[] and len(pair['runs'])==2
    for s in snapshots:require(s)
    for r,name in zip(pair['runs'],('cinema_a.glb','cinema_b.glb')):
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
    builder_ast=ast.parse(builder)
    assert not any(isinstance(node,ast.Constant) and isinstance(node.value,str) and 'specification.json' in node.value for node in ast.walk(builder_ast))
    assert not any(isinstance(node,ast.Import) and any(alias.name.split('.')[0]=='acceptance' for alias in node.names) or isinstance(node,ast.ImportFrom) and node.module and node.module.split('.')[0]=='acceptance' for node in ast.walk(builder_ast))
    g=read(OUT/'parent-geometry.json');assert g['passed'] is True and not g['errors'] and g['sha256']==h and g['dependencies']==a.dependencies()
    assert len(g['directional_supports'])==17 and all(r['passed'] for r in g['directional_supports'])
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
    under_marquee=a.clearance(actual,[dict(name='conservative_under_marquee',min=[-2.7,-4.18,.21],max=[2.7,-3.1,2.69])])
    assert all(r['passed'] for r in under_marquee)
    doc=json.loads(raw[20:20+struct.unpack_from('<I',raw,12)[0]])
    mats={m['name']:m for m in doc['materials']};assert set(mats)==set(spec['materials']) and not doc.get('images') and not doc.get('textures')
    for name,e in spec['materials'].items():
        m=mats[name];p=m['pbrMetallicRoughness']
        assert np.max(abs(np.array(p['baseColorFactor'])-e['baseColorLinear']))<1e-6 and abs(p.get('metallicFactor',1)-e['metallic'])<1e-6 and abs(p.get('roughnessFactor',1)-e['roughness'])<1e-6
        assert m.get('alphaMode','OPAQUE')=='OPAQUE' and not any(m.get('emissiveFactor',[0,0,0]))
    for node in doc['nodes']:
        if 'mesh' not in node:continue
        for p in doc['meshes'][node['mesh']]['primitives']:
            assert set(p['attributes'])=={'POSITION','NORMAL','TEXCOORD_0'} and doc['materials'][p['material']]['name']==spec['parts'][node['name']]['material']
            uv=doc['accessors'][p['attributes']['TEXCOORD_0']];view=doc['bufferViews'][uv['bufferView']]
            assert uv['componentType']==5126 and uv['type']=='VEC2' and uv['count']==doc['accessors'][p['attributes']['POSITION']]['count']
            assert not uv.get('normalized',False) and 'sparse' not in uv and view.get('buffer',0)==0
            stride=view.get('byteStride',8);offset=view.get('byteOffset',0)+uv.get('byteOffset',0)
            end=offset+(uv['count']-1)*stride+8;assert stride>=8 and end<=view.get('byteOffset',0)+view['byteLength'] and end<=doc['buffers'][0]['byteLength']
            bin_header=20+struct.unpack_from('<I',raw,12)[0];assert raw[bin_header+4:bin_header+8]==b'BIN\x00'
            assert np.isfinite([struct.unpack_from('<2f',raw,bin_header+8+offset+i*stride) for i in range(uv['count'])]).all()
    manifest=read(RENDER/'manifest.json');visual=read(RENDER/'parent-visual-inspection.json')
    assert manifest['model_sha256']==h and identity(manifest['model'])==identity(model) and manifest['script_sha256']==a.sha(SOURCE/'render.py')
    assert set(manifest['images'])=={'whole','opposite','top','detail'} and manifest['imported_mesh_objects']==15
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
    return dict(passed=True,sha256=h,meshes=g['meshes'],triangles=g['triangles'],bytes=len(raw),materials=len(mats),bounds_z_up=g['bounds_z_up'],interfaces=len(g['interfaces']),distinct_pairs=g['distinct_pairs'],interface_mutations=sum(len(r['cases']) for r in g['interface_controls']),contributing_triangle_removals=sum(len(r['contributing_triangle_removals']) for r in g['interface_controls']),directional_supports=g['directional_supports'],under_marquee_clearance=under_marquee,shape_negative_controls=shape_controls,shape_mutations=sum(map(len,shape_controls.values())),nominal_scope='Separate nominal specification not consumed by builder; complete box solids for auditorium, entrance, roofs, marquee, posts and cosmetic panels are verified independently, with required supports and no promised interior.',recipe_negative_controls=recipe_controls,required_build_dependencies=len(build_files()),sources=[],acceptance_dependencies=a.dependencies(),parent_finalizer_sha256=a.sha(Path(__file__)),baseline_files=len(baseline),baseline_unchanged=len(baseline)-len(diff),observed_differences=diff,central_stop_present=Path('C:/Projects/regression-automation/state/STOP').exists(),human_appearance_approved=False,engine_integration=False,build_receipt_sha256=a.sha(BUILDOUT/'pair-receipt.json'),render_manifest_sha256=a.sha(RENDER/'manifest.json'),visual_receipt_sha256=a.sha(RENDER/'parent-visual-inspection.json'),limitations=visual['observations'])
def main():
    r=verify();p=OUT/'parent-completion.json'
    if p.exists():assert read(p)==r,'Do not overwrite changed receipt'
    else:
        with p.open('x',encoding='utf8') as f:json.dump(r,f,indent=2,ensure_ascii=False,allow_nan=False,default=a.encode)
    print(json.dumps({k:r[k] for k in ('passed','sha256','meshes','triangles','bytes','interfaces','shape_mutations','baseline_files','baseline_unchanged')},indent=2))
if __name__=='__main__':main()
