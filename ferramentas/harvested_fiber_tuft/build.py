"""Produce one guarded raw harvested-fiber GLB checkpoint; import-safe."""
import argparse, hashlib, importlib.util, json, math, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
HERE=ROOT/'ferramentas/harvested_fiber_tuft'
STAGING=ROOT/'output/harvested-fiber-tuft/staging'
ASSET='harvested_fiber_tuft'; OWNER='fuel-market-urban-industrial-follow-on'
MIXAR=Path('C:/Program Files/Mixar/mixar.exe')

def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def evidence_exists(out):
    prefix=(out.stem+'.').casefold()
    return out.exists() or (out.parent.is_dir() and any(p.name.casefold().startswith(prefix) for p in out.parent.iterdir()))
def guard(expected=None):
    c=json.loads((HERE/'ownership.json').read_text(encoding='utf8')); p=json.loads((HERE/'production.json').read_text(encoding='utf8'))
    if c.get('asset_id')!=ASSET or c.get('owner')!=OWNER or not c.get('token') or c.get('status') not in ('reserved','visual_resource_delivered_human_engine_integration_pending'): raise RuntimeError('Invalid ownership')
    if p.get('asset_id')!=ASSET or p.get('owner')!=OWNER or p.get('status') not in ('claimed_production_pending','visual_resource_delivered_human_engine_integration_pending') or p.get('claim')!='ferramentas/harvested_fiber_tuft/ownership.json' or p.get('scope')!=c.get('scope') or p.get('output')!='output/harvested-fiber-tuft': raise RuntimeError('Invalid production')
    if not Path('C:/Projects/regression-automation/state/STOP').is_file(): raise RuntimeError('STOP marker missing')
    state=(c['asset_id'],c['owner'],c['token'],c['scope'],p['claim'],p.get('model'),p['output'])
    if expected is not None and state!=expected: raise RuntimeError('Stable ownership identity changed')
    return state

def build(out,state):
    import bpy
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    mats=[]
    for name,color in [('Pale fiber analytical',(.48,.36,.19,1)),('Dark fiber analytical',(.31,.245,.14,1))]:
        mat=bpy.data.materials.new(name); mat.use_nodes=True
        bs=mat.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=color; bs.inputs['Metallic'].default_value=0; bs.inputs['Roughness'].default_value=.94
        mats.append(mat)
    for i in range(9):
        length=.150-.006*(i%3); xoffset=.003*((i%3)-1); base_y=.0045*(i-4)
        verts=[]
        for k in range(9):
            t=k/8; taper=.35 if k in (0,8) else .75 if k in (1,7) else 1
            for j in range(8):
                phi=2*math.pi*j/8
                verts.append((xoffset+(t-.5)*length,base_y+.00065*math.sin(math.pi*(t+.15*i))+.0015*taper*math.cos(phi),.0006+.0006*taper*math.sin(phi)))
        faces=[]
        for k in range(8):
            for j in range(8):
                a=k*8+j; d=k*8+(j+1)%8; b=(k+1)*8+j; c=(k+1)*8+(j+1)%8
                faces.extend(((a,d,c),(a,c,b)))
        for j in range(1,7):
            faces.append((0,j+1,j)); faces.append((64,64+j,64+j+1))
        name=f'fiber_{i+1:02d}'; mesh=bpy.data.meshes.new(name); mesh.from_pydata(verts,[],faces); mesh.update()
        obj=bpy.data.objects.new(name,mesh); bpy.context.collection.objects.link(obj); mesh.materials.append(mats[i%2])
        uv=mesh.uv_layers.new(name='UVMap')
        for face in mesh.polygons:
            points=[mesh.vertices[mesh.loops[li].vertex_index].co for li in face.loop_indices]
            u=(points[1]-points[0]).normalized(); v=face.normal.cross(u).normalized()
            for li,point in zip(face.loop_indices,points): uv.data[li].uv=((point-points[0]).dot(u),(point-points[0]).dot(v))
    guard(state); STAGING.mkdir(parents=True,exist_ok=True)
    if evidence_exists(out): raise FileExistsError('Same-stem evidence appeared')
    with out.open('xb'): pass
    guard(state); bpy.ops.object.select_all(action='SELECT')
    import io_scene_gltf2.blender.exp.primitive_extract as extractor
    old=extractor.ROUNDING_DIGIT
    try:
        extractor.ROUNDING_DIGIT=7
        result=bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
    finally:
        extractor.ROUNDING_DIGIT=old
    if 'FINISHED' not in result: raise RuntimeError('GLB export failed')
    guard(state); print('EXPORT_RESULT',sorted(result),flush=True)

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--output',required=True); ap.add_argument('--inner',action='store_true'); args=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:])
    out=Path(args.output).resolve(); stage=STAGING.resolve()
    if not stage.is_relative_to(ROOT) or out.parent!=stage or out.suffix!='.glb': raise ValueError('Output must be GLB directly in own staging')
    if evidence_exists(out): raise FileExistsError('Output or same-stem evidence exists')
    state=guard()
    if args.inner: build(out,state); return
    cmd=[str(MIXAR),'-b','--factory-startup','--python-exit-code','5','--python',str(Path(__file__).resolve()),'--','--output',str(out),'--inner']
    proc=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf8',errors='replace')
    guard(state)
    if proc.returncode: raise RuntimeError('Mixar failed with exit '+str(proc.returncode)+'\n'+proc.stdout)
    inspector=load('portable_readonly',ROOT/'ferramentas/portable_fuel_container/build.py'); normal=load('hose_readonly',ROOT/'ferramentas/transfer_hose_prop/build.py')
    report=inspector.inspect(out); report['normal_uv_audit']=normal.normals_audit(out)
    report.update({'asset_id':ASSET,'status':'raw_checkpoint_not_approved','builder_sha256':digest(Path(__file__)),'method':'Original local scripted Mixar/bpy solid fiber geometry; analytical materials; no external service or image sources','source_images':[],'authored_coordinates':'Z-up, metres; glTF Y-up','builder_recipe':{'strips':9,'sections_per_strip':9,'cross_vertices':8,'flat_triangles':True,'export_tangents':True,'precision_override':'Process-local io_scene_gltf2.blender.exp.primitive_extract.ROUNDING_DIGIT=7 during export, restored in finally; installed files unchanged'},'subprocess':{'command':cmd,'exit_code':proc.returncode,'combined_stdout_stderr':proc.stdout},'limitations':['Raw unrepaired checkpoint; independent topology, winding, separation, datum, geometry acceptance and visual review pending','No render, Godot, integration, collision, physics, gameplay or animation','Species selection, harvesting, icon and game integration remain pending'],'audit_scope':'GLB local mesh-space flat normals, UV and tangent frame; independent transform-aware validation pending'})
    for suffix in ('.build.json','.checkpoint.json','.audit.json'):
        guard(state)
        with out.with_suffix(suffix).open('x',encoding='utf8') as f: json.dump(report,f,indent=2,allow_nan=False); f.write('\n')
    guard(state); print(json.dumps({'sha256':report['sha256'],'triangles':report['triangles'],'meshes':report['meshes'],'primitives':report['primitives'],'images':report['images'],'bounds':report['position_accessor_bounds_gltf_local'],'tangent_audit':report['tangent_audit'],'normal_uv_audit':report['normal_uv_audit']}))
if __name__=='__main__': main()
