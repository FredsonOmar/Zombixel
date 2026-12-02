"""Build one original uncorrected rope checkpoint; safe to import."""
import argparse, hashlib, importlib.util, json, math, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
HERE=ROOT/'ferramentas/coiled_rope_prop'
STAGING=ROOT/'output/coiled-rope-prop/staging'
ASSET='coiled_rope_prop'; OWNER='fuel-market-urban-industrial-follow-on'
MIXAR=Path('C:/Program Files/Mixar/mixar.exe')
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def evidence_exists(out):
    prefix=(out.stem+'.').casefold()
    return out.exists() or (out.parent.is_dir() and any(p.name.casefold().startswith(prefix) for p in out.parent.iterdir()))
def guard(expected=None):
    c=json.loads((HERE/'ownership.json').read_text(encoding='utf8')); p=json.loads((HERE/'production.json').read_text(encoding='utf8'))
    if c.get('asset_id')!=ASSET or c.get('owner')!=OWNER or not c.get('token') or c.get('status') not in ('reserved','visual_resource_delivered_human_engine_integration_pending'): raise RuntimeError('Invalid ownership')
    if p.get('asset_id')!=ASSET or p.get('owner')!=OWNER or p.get('status') not in ('claimed_production_pending','visual_resource_delivered_human_engine_integration_pending') or p.get('claim')!='ferramentas/coiled_rope_prop/ownership.json' or p.get('scope')!=c.get('scope'): raise RuntimeError('Invalid production')
    if not Path('C:/Projects/regression-automation/state/STOP').is_file(): raise RuntimeError('STOP marker missing')
    state=(c['asset_id'],c['owner'],c['token'],c['scope'],p['claim'])
    if expected is not None and state!=expected: raise RuntimeError('Stable ownership identity changed')
    return state

def build(out,state):
    import bpy
    from mathutils import Vector
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    verts=[]; k=.024/(2*math.pi)
    for i in range(241):
        t=2*math.pi*i/96; r=.04+k*t
        tangent=Vector((k*math.cos(t)-r*math.sin(t),k*math.sin(t)+r*math.cos(t),0)).normalized()
        normal=tangent.cross(Vector((0,0,1)))
        center=Vector((r*math.cos(t),r*math.sin(t),.00672))
        for j in range(12):
            phi=2*math.pi*j/12; rho=.006*(1+.12*math.cos(3*phi-math.pi/2-12*t))
            verts.append(tuple(center+rho*(math.cos(phi)*normal+math.sin(phi)*Vector((0,0,1)))))
    faces=[]
    for i in range(240):
        for j in range(12):
            a=i*12+j; b=(i+1)*12+j; c=(i+1)*12+(j+1)%12; d=i*12+(j+1)%12
            faces.extend(((a,b,c),(a,c,d)))
    for j in range(1,11):
        faces.append((0,j,j+1)); faces.append((240*12,240*12+j+1,240*12+j))
    mesh=bpy.data.meshes.new('solid_twisted_rope'); mesh.from_pydata(verts,[],faces); mesh.update()
    ob=bpy.data.objects.new('solid_twisted_rope',mesh); bpy.context.collection.objects.link(ob)
    mat=bpy.data.materials.new('Warm hemp analytical'); mat.use_nodes=True; bs=mat.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=(.32,.22,.12,1); bs.inputs['Metallic'].default_value=0; bs.inputs['Roughness'].default_value=.9; mesh.materials.append(mat)
    uv=mesh.uv_layers.new(name='UVMap')
    for f in mesh.polygons:
        pts=[mesh.vertices[mesh.loops[li].vertex_index].co for li in f.loop_indices]
        u=(pts[1]-pts[0]).normalized(); v=f.normal.cross(u).normalized()
        for li,p in zip(f.loop_indices,pts): uv.data[li].uv=((p-pts[0]).dot(u),(p-pts[0]).dot(v))
    guard(state); STAGING.mkdir(parents=True,exist_ok=True)
    if evidence_exists(out): raise FileExistsError('Same-stem evidence appeared')
    with out.open('xb'): pass
    guard(state); bpy.ops.object.select_all(action='SELECT')
    # Installed exporter rounds T.xyz to 4 decimals without renormalizing it.
    # This override lives only in this owned authoring process; no app files change.
    import io_scene_gltf2.blender.exp.primitive_extract as extractor
    previous_precision=extractor.ROUNDING_DIGIT
    try:
        extractor.ROUNDING_DIGIT=7
        result=bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
    finally:
        extractor.ROUNDING_DIGIT=previous_precision
    if 'FINISHED' not in result: raise RuntimeError('GLB export failed')
    guard(state); print('EXPORT_RESULT',sorted(result),flush=True)

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path); module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module); return module

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--output',required=True); ap.add_argument('--inner',action='store_true'); args=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:])
    out=Path(args.output).resolve(); stage=STAGING.resolve()
    if not stage.is_relative_to(ROOT) or out.parent!=stage or out.suffix.lower()!='.glb': raise ValueError('Output must be GLB directly in own staging')
    if evidence_exists(out): raise FileExistsError('Output or same-stem evidence exists')
    state=guard()
    if args.inner: build(out,state); return
    cmd=[str(MIXAR),'-b','--factory-startup','--python-exit-code','5','--python',str(Path(__file__).resolve()),'--','--output',str(out),'--inner']
    proc=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf8',errors='replace')
    guard(state)
    if proc.returncode: raise RuntimeError('Mixar failed with exit '+str(proc.returncode)+'\n'+proc.stdout)
    inspector=load('portable_readonly',ROOT/'ferramentas/portable_fuel_container/build.py'); normal=load('hose_readonly',ROOT/'ferramentas/transfer_hose_prop/build.py')
    report=inspector.inspect(out); report['normal_uv_audit']=normal.normals_audit(out)
    report.update({'asset_id':ASSET,'status':'raw_checkpoint_not_approved','builder_sha256':digest(Path(__file__)),'method':'Original local Mixar/bpy scripted solid one-mesh rope, analytical material, no external service, prior GLB or images','source_images':[],'authored_coordinates':'Z-up, artistic/revisable; glTF Y-up','subprocess':{'command':cmd,'exit_code':proc.returncode,'combined_stdout_stderr':proc.stdout},'limitations':['Raw unrepaired checkpoint; independent geometric topology/endcap winding verification and visual review not performed','No render, Godot, runtime integration, collision, physics, navigation, animation, gameplay, loot or icon','No engineering, length, load, handling or safety certification'],'audit_scope':'GLB local mesh-space flat normals and tangent frame against exported UV derivatives; no transform-aware independent validation'})
    for suffix in ('.build.json','.checkpoint.json','.audit.json'):
        guard(state)
        with out.with_suffix(suffix).open('x',encoding='utf8') as f: json.dump(report,f,indent=2,allow_nan=False); f.write('\n')
    guard(state); print(json.dumps({'sha256':report['sha256'],'triangles':report['triangles'],'meshes':report['meshes'],'tangent_audit':report['tangent_audit'],'normal_uv_audit':report['normal_uv_audit']}))
if __name__=='__main__': main()
