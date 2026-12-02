"""Build one original static rural pump raw checkpoint; safe to import."""
import argparse, hashlib, importlib.util, json, math, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT / 'ferramentas/rural_hand_pump'
STAGING = ROOT / 'output/rural-hand-pump/staging'
ASSET = 'rural_hand_pump'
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
    if p.get('asset_id') != ASSET or p.get('owner') != OWNER or p.get('claim') != 'ferramentas/rural_hand_pump/ownership.json' or p.get('scope') != c.get('scope'):
        raise RuntimeError('Invalid production')
    if not Path('C:/Projects/regression-automation/state/STOP').is_file():
        raise RuntimeError('STOP marker missing')
    state = (c['token'], c['asset_id'], c['owner'], c['scope'], p['asset_id'], p['owner'], p['claim'], p['scope'], p.get('model'), p.get('output'))
    if expected is not None and state != expected:
        raise RuntimeError('Stable ownership or production identity changed')
    return state

def build(out, state):
    import bpy
    from mathutils import Vector
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    def make_material(name, color, roughness):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bs = m.node_tree.nodes.get('Principled BSDF')
        bs.inputs['Base Color'].default_value = color
        bs.inputs['Metallic'].default_value = 0
        bs.inputs['Roughness'].default_value = roughness
        return m
    def mesh_part(name,verts,faces,mat):
        mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update()
        obj=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(obj);mesh.materials.append(mat)
        uv=mesh.uv_layers.new(name='UVMap')
        for face in mesh.polygons:
            points=[mesh.vertices[mesh.loops[i].vertex_index].co for i in face.loop_indices]
            u=(points[1]-points[0]).normalized();v=face.normal.cross(u).normalized()
            for li,point in zip(face.loop_indices,points):uv.data[li].uv=((point-points[0]).dot(u),(point-points[0]).dot(v))
    def box(name,lo,hi,mat):
        import itertools
        verts=list(itertools.product(*zip(lo,hi)))
        faces=[(0,1,3),(0,3,2),(4,6,7),(4,7,5),(0,4,5),(0,5,1),(2,3,7),(2,7,6),(0,2,6),(0,6,4),(1,5,7),(1,7,3)]
        mesh_part(name,verts,faces,mat)
    def cylinder(name,r,z0,z1,n,phase,mat):
        verts=[(r*math.cos(phase+2*math.pi*j/n),r*math.sin(phase+2*math.pi*j/n),z) for z in (z0,z1) for j in range(n)]
        faces=[]
        for j in range(n):
            k=(j+1)%n;faces.extend(((j,k,n+k),(j,n+k,n+j)))
        for j in range(1,n-1):faces.extend(((0,j+1,j),(n,n+j,n+j+1)))
        mesh_part(name,verts,faces,mat)
    stone=make_material('Mineral plinth analytical',(.28,.30,.28,1),.92)
    green=make_material('Cast green analytical',(.085,.19,.13,1),.68)
    metal=make_material('Dark lever analytical',(.095,.105,.10,1),.62)
    grip=make_material('Matte grip analytical',(.035,.040,.036,1),.88)
    box('plinth',(-.30,-.25,0),(.30,.25,.08),stone)
    cylinder('flange',.18,.08,.15,24,0,green)
    cylinder('body',.14,.15,.84,16,math.pi/16,green)
    box('shoulder',(-.07,-.07,.84),(.07,.07,.96),green)
    box('pivot',(-.07,-.05,.96),(.07,.05,1.05),metal)
    box('lever',(-.48,-.025,1.00),(-.07,.025,1.05),metal)
    box('grip',(-.60,-.035,.995),(-.48,.035,1.055),grip)
    plane=.14*math.cos(math.pi/16)
    box('spout',(plane,-.024,.66),(.40,.024,.72),green)
    box('closed_tip',(.34,-.024,.59),(.40,.024,.66),green)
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
    if args.inner:
        build(out,state)
        return
    cmd=[str(MIXAR),'-b','--factory-startup','--python-exit-code','5','--python',str(Path(__file__).resolve()),'--','--output',str(out),'--inner']
    proc=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf8',errors='replace')
    guard(state)
    if proc.returncode:
        raise RuntimeError('Mixar failed with exit '+str(proc.returncode)+'\n'+proc.stdout)
    inspector=load('portable_readonly',ROOT/'ferramentas/portable_fuel_container/build.py')
    normal=load('hose_readonly',ROOT/'ferramentas/transfer_hose_prop/build.py')
    report=inspector.inspect(out)
    report['normal_uv_audit']=normal.normals_audit(out)
    report.update({'asset_id':ASSET,'status':'raw_checkpoint_not_approved','builder_sha256':digest(Path(__file__)),'method':'Original local scripted Mixar/bpy geometry; analytical materials; no external service or image sources','source_images':[],'authored_coordinates':'Z-up, artistic and revisable metres; glTF Y-up','builder_recipe':{'flange_sectors':24,'body_sectors':16,'parts':9,'flat_triangles':True,'export_tangents':True,'precision_override':'Process-local io_scene_gltf2.blender.exp.primitive_extract.ROUNDING_DIGIT=7 during export, restored in finally; installed files unchanged'},'subprocess':{'command':cmd,'exit_code':proc.returncode,'combined_stdout_stderr':proc.stdout},'limitations':['Raw unrepaired checkpoint; independent geometry, contact and winding acceptance and visual review pending','No render, Godot, integration, collision, physics, gameplay or animation','Static original pump visual only; closed cosmetic spout/no fluid passage, moving mechanism, water, pressure, engineering or safety claims'],'audit_scope':'GLB local mesh-space flat normals, UV and tangent frame; independent transform-aware validation pending'})
    for suffix in ('.build.json','.checkpoint.json','.audit.json'):
        guard(state)
        with out.with_suffix(suffix).open('x',encoding='utf8') as f:
            json.dump(report,f,indent=2,allow_nan=False)
            f.write('\n')
    guard(state)
    print(json.dumps({'sha256':report['sha256'],'triangles':report['triangles'],'meshes':report['meshes'],'primitives':report['primitives'],'images':report['images'],'bounds':report['position_accessor_bounds_gltf_local'],'tangent_audit':report['tangent_audit'],'normal_uv_audit':report['normal_uv_audit']}))

if __name__=='__main__':
    main()
