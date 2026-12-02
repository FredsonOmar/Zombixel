"""Produce one unapproved raw medical-carton checkpoint; safe to import."""
import argparse, hashlib, importlib.util, json, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
HERE=ROOT/'ferramentas/common_medical_carton'
STAGING=ROOT/'output/common-medical-carton/staging'
ASSET='common_medical_carton'; OWNER='fuel-market-urban-industrial-follow-on'
MIXAR=Path('C:/Program Files/Mixar/mixar.exe')

def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def evidence_exists(out):
    prefix=(out.stem+'.').casefold()
    return out.exists() or (out.parent.is_dir() and any(p.name.casefold().startswith(prefix) for p in out.parent.iterdir()))
def guard(expected=None):
    c=json.loads((HERE/'ownership.json').read_text(encoding='utf8'))
    p=json.loads((HERE/'production.json').read_text(encoding='utf8'))
    if c.get('asset_id')!=ASSET or c.get('owner')!=OWNER or not c.get('token') or c.get('status') not in ('reserved','visual_resource_delivered_human_engine_integration_pending'): raise RuntimeError('Invalid ownership')
    if p.get('asset_id')!=ASSET or p.get('owner')!=OWNER or p.get('status') not in ('claimed_production_pending','visual_resource_delivered_human_engine_integration_pending') or p.get('claim')!='ferramentas/common_medical_carton/ownership.json' or p.get('scope')!=c.get('scope'): raise RuntimeError('Invalid production')
    if not Path('C:/Projects/regression-automation/state/STOP').is_file(): raise RuntimeError('STOP marker missing')
    state=(c['token'],c['asset_id'],c['owner'],c['scope'],p['asset_id'],p['owner'],p['claim'],p['scope'],p.get('model'),p.get('output'))
    if expected is not None and state!=expected: raise RuntimeError('Stable ownership or production identity changed')
    return state

def build(out,state):
    import bpy
    from mathutils import Vector
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    def material(name,color):
        m=bpy.data.materials.new(name); m.use_nodes=True
        bs=m.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=color; bs.inputs['Metallic'].default_value=0; bs.inputs['Roughness'].default_value=.88
        return m
    warm=material('Warm offwhite analytical',(.72,.69,.61,1)); blue=material('Muted blue analytical',(.12,.25,.28,1))
    def box(name,x0,x1,y0,y1,z0,z1,mat):
        foot=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
        verts=[(x,y,z) for z in (z0,z1) for x,y in foot]
        faces=[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)]
        mesh=bpy.data.meshes.new(name); mesh.from_pydata(verts,[],faces); mesh.update()
        obj=bpy.data.objects.new(name,mesh); bpy.context.collection.objects.link(obj); mesh.materials.append(mat)
        uv=mesh.uv_layers.new(name='UVMap')
        for face in mesh.polygons:
            normal=face.normal.normalized(); axis=min((Vector((1,0,0)),Vector((0,1,0)),Vector((0,0,1))),key=lambda a:abs(a.dot(normal)))
            u=(axis-normal*axis.dot(normal)).normalized(); v=normal.cross(u).normalized()
            pts=[mesh.vertices[mesh.loops[i].vertex_index].co for i in face.loop_indices]
            us=[p.dot(u) for p in pts]; vs=[p.dot(v) for p in pts]; du=max(us)-min(us); dv=max(vs)-min(vs)
            if min(du,dv)<1e-9: raise ValueError('Degenerate face UV')
            for i in face.loop_indices:
                pt=mesh.vertices[mesh.loops[i].vertex_index].co; uv.data[i].uv=((pt.dot(u)-min(us))/du,(pt.dot(v)-min(vs))/dv)
        bpy.context.view_layer.objects.active=obj; obj.select_set(True); mod=obj.modifiers.new('Triangulate','TRIANGULATE'); bpy.ops.object.modifier_apply(modifier=mod.name); obj.select_set(False)
    box('body',-.06,.06,-.0225,.0225,0,.075,warm)
    box('top_flap',-.058,.058,-.0215,.0215,.075,.0762,warm)
    box('blue_panel',-.052,-.034,-.0229,-.0225,.010,.065,blue)
    guard(state); STAGING.mkdir(parents=True,exist_ok=True)
    if evidence_exists(out): raise FileExistsError('Same-stem evidence appeared')
    with out.open('xb'): pass
    guard(state); bpy.ops.object.select_all(action='SELECT')
    result=bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
    if 'FINISHED' not in result: raise RuntimeError('GLB export failed')
    guard(state); print('EXPORT_RESULT',sorted(result),flush=True)

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--output',required=True); ap.add_argument('--inner',action='store_true')
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:])
    out=Path(args.output).resolve(); stage=STAGING.resolve()
    if not stage.is_relative_to(ROOT) or out.parent!=stage or out.suffix!='.glb': raise ValueError('Output must be GLB directly in own staging')
    if evidence_exists(out): raise FileExistsError('Output or same-stem evidence exists')
    state=guard()
    if args.inner: build(out,state); return
    cmd=[str(MIXAR),'-b','--factory-startup','--python-exit-code','5','--python',str(Path(__file__).resolve()),'--','--output',str(out),'--inner']
    proc=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf8',errors='replace')
    guard(state)
    if proc.returncode: raise RuntimeError('Mixar failed with exit '+str(proc.returncode)+'\n'+proc.stdout)
    def load(name,path):
        spec=importlib.util.spec_from_file_location(name,path); module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module); return module
    inspector=load('portable_readonly',ROOT/'ferramentas/portable_fuel_container/build.py'); normal=load('hose_readonly',ROOT/'ferramentas/transfer_hose_prop/build.py')
    report=inspector.inspect(out); report['normal_uv_audit']=normal.normals_audit(out)
    report.update({'asset_id':ASSET,'status':'raw_checkpoint_not_approved','builder_sha256':digest(Path(__file__)),'method':'Original local Mixar/bpy geometry; two analytical materials, no external service or images','source_images':[],'authored_coordinates':'Z-up, metres artistic and revisable; glTF Y-up','subprocess':{'command':cmd,'exit_code':proc.returncode,'combined_stdout_stderr':proc.stdout},'limitations':['Raw unrepaired checkpoint; independent geometry acceptance and visual review pending','No render, Godot, integration, gameplay, animation or certification','Closed generic packaging only; no contents claimed'],'audit_scope':'GLB local mesh-space normals and tangent frame; independent transform-aware validation pending'})
    for suffix in ('.build.json','.checkpoint.json','.audit.json'):
        guard(state)
        with out.with_suffix(suffix).open('x',encoding='utf8') as f: json.dump(report,f,indent=2,allow_nan=False); f.write('\n')
    guard(state); print(json.dumps({'sha256':report['sha256'],'triangles':report['triangles'],'meshes':report['meshes'],'materials':report['materials'],'bounds':report['position_accessor_bounds_gltf_local'],'tangent_audit':report['tangent_audit'],'normal_uv_audit':report['normal_uv_audit']}))
if __name__=='__main__': main()
