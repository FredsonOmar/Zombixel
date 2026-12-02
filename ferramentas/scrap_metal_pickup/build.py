"""Build exactly one raw local scrap-metal checkpoint; safe to import."""
import argparse, hashlib, importlib.util, json, math, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
HERE=ROOT/'ferramentas/scrap_metal_pickup'
STAGING=ROOT/'output/scrap-metal-pickup/staging'
ASSET='scrap_metal_pickup'; OWNER='fuel-market-urban-industrial-follow-on'
MIXAR=Path('C:/Program Files/Mixar/mixar.exe')

def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def evidence_exists(out):
    prefix=(out.stem+'.').casefold()
    return out.exists() or (out.parent.is_dir() and any(p.name.casefold().startswith(prefix) for p in out.parent.iterdir()))
def guard(expected=None):
    cp=HERE/'ownership.json'; pp=HERE/'production.json'
    c=json.loads(cp.read_text(encoding='utf8')); p=json.loads(pp.read_text(encoding='utf8'))
    if c.get('asset_id')!=ASSET or c.get('owner')!=OWNER or not c.get('token') or c.get('status') not in ('reserved','visual_resource_delivered_human_engine_integration_pending'): raise RuntimeError('Invalid ownership')
    if p.get('asset_id')!=ASSET or p.get('owner')!=OWNER or p.get('status') not in ('claimed_production_pending','visual_resource_delivered_human_engine_integration_pending') or p.get('claim')!='ferramentas/scrap_metal_pickup/ownership.json' or p.get('scope')!=c.get('scope'): raise RuntimeError('Invalid production')
    if not Path('C:/Projects/regression-automation/state/STOP').is_file(): raise RuntimeError('STOP marker missing')
    state=(c['token'],digest(cp),digest(pp))
    if expected is not None and state!=expected: raise RuntimeError('Ownership or production changed')
    return state

def build(out,state):
    import bpy
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    def mat(name,color,metal,rough):
        m=bpy.data.materials.new(name); m.use_nodes=True; bs=m.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=color; bs.inputs['Metallic'].default_value=metal; bs.inputs['Roughness'].default_value=rough; return m
    steel=mat('Brown grey analytical',(.19,.18,.155,1),.65,.72); dark=mat('Dark metal analytical',(.10,.115,.11,1),.7,.60)
    def obj(name,verts,faces,material):
        mesh=bpy.data.meshes.new(name); mesh.from_pydata(verts,[],faces); mesh.update(); ob=bpy.data.objects.new(name,mesh); bpy.context.collection.objects.link(ob); mesh.materials.append(material); uv=mesh.uv_layers.new(name='UVMap')
        for f in mesh.polygons:
            pts=[mesh.vertices[mesh.loops[i].vertex_index].co for i in f.loop_indices]; u=(pts[1]-pts[0]).normalized(); v=f.normal.cross(u).normalized()
            for li,p in zip(f.loop_indices,pts): uv.data[li].uv=((p-pts[0]).dot(u),(p-pts[0]).dot(v))
        return ob
    def extrude(name,poly,delta,material):
        n=len(poly); verts=[tuple(p) for p in poly]+[tuple(poly[i][j]+delta[j] for j in range(3)) for i in range(n)]; vectors=[Vector(x) for x in poly]
        tris=tessellate_polygon([vectors]); faces=[]
        for tri in tris:
            ids=list(tri)
            a,b,c=(vectors[i] for i in ids)
            if (b-a).cross(c-a).dot(Vector(delta))<0: ids.reverse()
            faces.extend([tuple(reversed(ids)),tuple(i+n for i in ids)])
        # The specified polygons are CCW relative to the positive extrusion axis.
        faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
        obj(name,verts,faces,material)
    plate=[(-.20,-.10),(0,-.10),(.02,-.08),(.02,.08),(0,.10),(-.20,.10),(-.22,.08),(-.22,-.08)]
    extrude('plate',[(x,y,0) for x,y in plate],(0,0,.006),steel)
    profile=[(.13,0),(.19,0),(.19,.006),(.136,.006),(.136,.050),(.13,.050)]
    extrude('angle',[(-.10,y,z) for y,z in profile],(.22,0,0),steel)
    n=24; verts=[]
    for x in (.07,.25):
        for r in (.020,.014):
            verts.extend((x,-.04+r*math.cos(2*math.pi*j/n),.020+r*math.sin(2*math.pi*j/n)) for j in range(n))
    faces=[]
    for j in range(n):
        k=(j+1)%n; a=j; b=k; c=2*n+k; d=2*n+j; ia=n+j; ib=n+k; ic=3*n+k; id=3*n+j
        faces.extend(((a,b,c,d),(ia,id,ic,ib),(a,ia,ib,b),(d,c,ic,id)))
    obj('tube',verts,faces,dark)
    guard(state); STAGING.mkdir(parents=True,exist_ok=True)
    if evidence_exists(out): raise FileExistsError('Same-stem evidence appeared')
    with out.open('xb'): pass
    guard(state); bpy.ops.object.select_all(action='SELECT')
    result=bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
    if 'FINISHED' not in result: raise RuntimeError('GLB export failed')
    guard(state); print('EXPORT_RESULT',sorted(result),flush=True)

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
    def load(name,path):
        spec=importlib.util.spec_from_file_location(name,path); module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module); return module
    inspector=load('portable_readonly',ROOT/'ferramentas/portable_fuel_container/build.py'); normal=load('hose_readonly',ROOT/'ferramentas/transfer_hose_prop/build.py')
    report=inspector.inspect(out); report['normal_uv_audit']=normal.normals_audit(out)
    report.update({'asset_id':ASSET,'status':'raw_checkpoint_not_approved','builder_sha256':digest(Path(__file__)),'method':'Original local Mixar/bpy scripted geometry, two analytical materials, no external service, prior GLB, or images','source_images':[],'authored_coordinates':'Z-up, metres artistic/revisable; glTF Y-up','subprocess':{'command':cmd,'exit_code':proc.returncode,'combined_stdout_stderr':proc.stdout},'limitations':['Raw uncorrected checkpoint; independent geometry audit and visual review not performed','No render, Godot, runtime integration, collision, physics, navigation, animation, gameplay, loot or icon','No engineering, mass, load or safety certification'],'audit_scope':'GLB local mesh-space normals and tangent frame; no transform-aware independent validation'})
    for suffix in ('.build.json','.checkpoint.json','.audit.json'):
        guard(state)
        with out.with_suffix(suffix).open('x',encoding='utf8') as f: json.dump(report,f,indent=2,allow_nan=False); f.write('\n')
    guard(state); print(json.dumps({'sha256':report['sha256'],'triangles':report['triangles'],'meshes':report['meshes'],'tangent_audit':report['tangent_audit'],'normal_uv_audit':report['normal_uv_audit']}))
if __name__=='__main__': main()
