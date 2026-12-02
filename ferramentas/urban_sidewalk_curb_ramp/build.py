"""Build one additive curb-depression street module raw checkpoint; safe to import."""
import argparse, hashlib, importlib.util, json, math, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT / 'ferramentas/urban_sidewalk_curb_ramp'
STAGING = ROOT / 'output/urban-sidewalk-curb-ramp/staging'
ASSET = 'urban_sidewalk_curb_ramp'
OWNER = 'fuel-market-urban-industrial-follow-on'
MIXAR = Path('C:/Program Files/Mixar/mixar.exe')

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def evidence_exists(out):
    prefix = (out.stem + '.').casefold()
    return out.exists() or (out.parent.is_dir() and any(p.name.casefold().startswith(prefix) for p in out.parent.iterdir()))

def guard(expected=None):
    c = json.loads((HERE/'ownership.json').read_text(encoding='utf8'))
    p = json.loads((HERE/'production.json').read_text(encoding='utf8'))
    if c.get('asset_id') != ASSET or c.get('owner') != OWNER or not c.get('token') or c.get('status') not in ('reserved', 'visual_resource_delivered_human_engine_integration_pending'):
        raise RuntimeError('Invalid ownership')
    if p.get('asset_id') != ASSET or p.get('owner') != OWNER or p.get('claim') != 'ferramentas/urban_sidewalk_curb_ramp/ownership.json' or p.get('scope') != c.get('scope'):
        raise RuntimeError('Invalid production')
    if not Path('C:/Projects/regression-automation/state/STOP').is_file():
        raise RuntimeError('STOP marker missing')
    state = (c['token'], c['asset_id'], c['owner'], c['scope'], p['asset_id'], p['owner'], p['claim'], p['scope'], p.get('model'), p.get('output'))
    if expected is not None and state != expected:
        raise RuntimeError('Stable ownership or production identity changed')
    return state

def source_records():
    data=json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))
    asphalt=next(p for p in data['assets'] if p['asset_id']=='asphalt_03')
    concrete=json.loads((ROOT/'assets/residential_quality/textures/dirty_concrete/PROVENANCE.json').read_text(encoding='utf8'))
    records=[]
    for family,entries in (('asphalt',asphalt['maps'].values()),('concrete',concrete['files'])):
        for e in entries:
            path=ROOT/e['path']
            if digest(path)!=e['sha256']:raise RuntimeError('Original source changed '+e['path'])
            records.append({'path':e['path'],'sha256':e['sha256'],'role':family+': '+e.get('role',path.stem),'license':'CC0-1.0 as declared in local Poly Haven provenance','use':'archived source albedo; derived gray used instead' if '_diff_' in path.name else 'consumed normal/roughness texture'})
    for e in json.loads((ROOT/'assets/environment_3d/urban_street_kit/derived/provenance.json').read_text(encoding='utf8')):
        if digest(ROOT/e['derivative'])!=e['sha256']:raise RuntimeError('Derived albedo changed')
        records.append({'path':e['derivative'],'sha256':e['sha256'],'role':'consumed derived grayscale albedo','license':'Derivative of declared CC0-1.0 local source','method':e['operation']})
    return records

def build(out, state):
    import bpy
    from mathutils import Vector
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    source=ROOT/'ferramentas/urban_street_kit/build.py'
    code=source.read_text(encoding='utf8')
    boundary="for name in ('straight','corner','crossroads','alley'):"
    if code.count(boundary)!=1:raise RuntimeError('Existing kit helper contract changed')
    namespace={'__file__':str(source),'__name__':'curb_readonly_kit_helpers'}
    exec(compile(code.split(boundary)[0],str(source),'exec'),namespace)
    joints=[-3.75,-2.5,-1.25,0,1.25,2.5,3.75]
    xs=sorted(set(namespace['joint_coords'](-5,5,joints)+[-1.5,-1.,1.,1.5]))
    ys=sorted(set(namespace['joint_coords'](-5,5,[-4.1,4.1])+[y for y,z in namespace['PROFILE']]+[-4.5,4.5]))
    verts=[]
    for x in xs:
        fx=max(0.,min(1.,(1.5-abs(x))/.5))
        for y in ys:
            ay=abs(y);base=0. if ay<=3 else min(.15,(ay-3)/.04*.15)
            fy=max(0.,min(1.,(4.5-ay)/1.3))
            height=base*(1.-fx*fy)
            depression=0.
            if ay>3.2:depression=max(namespace['score'](x,joints),namespace['score'](y,[-4.1,4.1]))
            elif ay>3.04:depression=namespace['score'](x,joints,depth=.004)
            height-=depression*(height/.15)
            verts.append((x,y,height))
    n=len(ys);faces=[];materials=[]
    for ix in range(len(xs)-1):
        for iy in range(n-1):
            a=ix*n+iy;b=a+n;c=b+1;d=a+1
            faces.extend(((a,b,c),(a,c,d)))
            y=abs((ys[iy]+ys[iy+1])*.5);role=0 if y<3 else (2 if y<3.2 else 1)
            materials.extend((role,role))
    namespace['add_mesh']('Street_with_opposed_curb_ramps',verts,faces,materials)
    guard(state)
    STAGING.mkdir(parents=True, exist_ok=True)
    if evidence_exists(out):
        raise FileExistsError('Same-stem evidence appeared')
    with out.open('xb'):
        pass
    guard(state)
    bpy.ops.object.select_all(action='SELECT')
    import io_scene_gltf2.blender.exp.primitive_extract as extractor
    previous_precision=extractor.ROUNDING_DIGIT
    try:
        extractor.ROUNDING_DIGIT=7
        result=bpy.ops.export_scene.gltf(filepath=str(out), export_format='GLB', export_tangents=True, export_yup=True, export_apply=True)
    finally:
        extractor.ROUNDING_DIGIT=previous_precision
    if 'FINISHED' not in result:
        raise RuntimeError('GLB export failed')
    guard(state)
    print('EXPORT_RESULT', sorted(result), flush=True)

def load(name, path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    parser.add_argument('--inner', action='store_true')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:])
    out=Path(args.output).resolve()
    stage=STAGING.resolve()
    if not stage.is_relative_to(ROOT) or out.parent != stage or out.suffix != '.glb':
        raise ValueError('Output must be GLB directly in own staging')
    if evidence_exists(out):
        raise FileExistsError('Output or same-stem evidence exists')
    state=guard()
    source_before=source_records()
    if args.inner:
        build(out,state)
        return
    cmd=[str(MIXAR),'-b','--factory-startup','--python-exit-code','5','--python',str(Path(__file__).resolve()),'--','--output',str(out),'--inner']
    proc=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf8',errors='replace')
    guard(state)
    if source_records()!=source_before:raise RuntimeError('Source maps changed during export')
    if proc.returncode:
        raise RuntimeError('Mixar failed with exit '+str(proc.returncode)+'\n'+proc.stdout)
    inspector=load('portable_readonly',ROOT/'ferramentas/portable_fuel_container/build.py')
    normal=load('hose_readonly',ROOT/'ferramentas/transfer_hose_prop/build.py')
    report=inspector.inspect(out)
    report['normal_uv_audit']=normal.normals_audit(out)
    report.update({'asset_id':ASSET,'status':'raw_checkpoint_not_approved','builder_sha256':digest(Path(__file__)),'method':'Original local scripted Mixar/bpy geometry; reuses existing local asphalt/concrete PBR and authored gray derivatives; no external service or downloads','source_images':source_records(),'authored_coordinates':'Z-up, artistic and revisable metres; glTF Y-up','builder_recipe':{'modules':1,'opposed_curb_depressions':2,'flat_triangles':True,'export_tangents':True,'precision_override':'Process-local io_scene_gltf2.blender.exp.primitive_extract.ROUNDING_DIGIT=7 during export, restored in finally; installed files unchanged'},'subprocess':{'command':cmd,'exit_code':proc.returncode,'combined_stdout_stderr':proc.stdout},'limitations':['Raw unrepaired checkpoint; independent geometry, contact and winding acceptance and visual review pending','No render, Godot, integration, collision, physics, gameplay or animation','Static artistic street module only; no traffic, certified accessibility, drainage, collision or roadway engineering/safety claims'],'audit_scope':'GLB local mesh-space flat normals, UV and tangent frame; independent transform-aware validation pending'})
    for suffix in ('.build.json','.checkpoint.json','.audit.json'):
        guard(state)
        with out.with_suffix(suffix).open('x',encoding='utf8') as f:
            json.dump(report,f,indent=2,allow_nan=False)
            f.write('\n')
    guard(state)
    print(json.dumps({'sha256':report['sha256'],'triangles':report['triangles'],'meshes':report['meshes'],'primitives':report['primitives'],'images':report['images'],'bounds':report['position_accessor_bounds_gltf_local'],'tangent_audit':report['tangent_audit'],'normal_uv_audit':report['normal_uv_audit']}))

if __name__=='__main__':
    main()
