"""Build one original fictional vial raw checkpoint; safe to import."""
import argparse, hashlib, importlib.util, json, math, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT / 'ferramentas/rare_cure_vial'
STAGING = ROOT / 'output/rare-cure-vial/staging'
ASSET = 'rare_cure_vial'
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
    if p.get('asset_id') != ASSET or p.get('owner') != OWNER or p.get('status') not in ('claimed_production_pending', 'visual_resource_delivered_human_engine_integration_pending') or p.get('claim') != 'ferramentas/rare_cure_vial/ownership.json' or p.get('scope') != c.get('scope'):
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
    def make_part(name, profiles, mat):
        n = 24
        verts = [(r*math.cos(2*math.pi*j/n), r*math.sin(2*math.pi*j/n), z) for z,r in profiles for j in range(n)]
        faces = []
        for ring in range(len(profiles)-1):
            for j in range(n):
                a=ring*n+j; b=ring*n+(j+1)%n; c=(ring+1)*n+(j+1)%n; d=(ring+1)*n+j
                faces.extend(((a,b,c),(a,c,d)))
        top=(len(profiles)-1)*n
        for j in range(1,n-1):
            faces.append((0,j+1,j))
            faces.append((top,top+j,top+j+1))
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(verts, [], faces)
        mesh.update()
        obj=bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        mesh.materials.append(mat)
        uv=mesh.uv_layers.new(name='UVMap')
        for face in mesh.polygons:
            points=[mesh.vertices[mesh.loops[i].vertex_index].co for i in face.loop_indices]
            u=(points[1]-points[0]).normalized()
            v=face.normal.cross(u).normalized()
            for li, point in zip(face.loop_indices, points):
                uv.data[li].uv=((point-points[0]).dot(u),(point-points[0]).dot(v))
    make_part('body_shoulder',[(0,.022),(.054,.022),(.068,.012)],make_material('Matte teal analytical',(.13,.34,.32,1),.52))
    make_part('neck',[(.068,.012),(.076,.012)],make_material('Neutral collar analytical',(.60,.63,.58,1),.70))
    make_part('cap',[(.076,.016),(.091,.016)],make_material('Warm cap analytical',(.42,.23,.08,1),.62))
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
    report.update({'asset_id':ASSET,'status':'raw_checkpoint_not_approved','builder_sha256':digest(Path(__file__)),'method':'Original local scripted Mixar/bpy geometry; analytical materials; no external service or image sources','source_images':[],'authored_coordinates':'Z-up, artistic and revisable metres; glTF Y-up','builder_recipe':{'rings':24,'flat_triangles':True,'export_tangents':True,'precision_override':'Process-local io_scene_gltf2.blender.exp.primitive_extract.ROUNDING_DIGIT=7 during export, restored in finally; installed files unchanged'},'subprocess':{'command':cmd,'exit_code':proc.returncode,'combined_stdout_stderr':proc.stdout},'limitations':['Raw unrepaired checkpoint; independent geometry, contact and winding acceptance and visual review pending','No render, Godot, integration, collision, physics, gameplay or animation','Fictional visual only; no medical identity, contents, use or safety claims'],'audit_scope':'GLB local mesh-space flat normals, UV and tangent frame; independent transform-aware validation pending'})
    for suffix in ('.build.json','.checkpoint.json','.audit.json'):
        guard(state)
        with out.with_suffix(suffix).open('x',encoding='utf8') as f:
            json.dump(report,f,indent=2,allow_nan=False)
            f.write('\n')
    guard(state)
    print(json.dumps({'sha256':report['sha256'],'triangles':report['triangles'],'meshes':report['meshes'],'primitives':report['primitives'],'images':report['images'],'bounds':report['position_accessor_bounds_gltf_local'],'tangent_audit':report['tangent_audit'],'normal_uv_audit':report['normal_uv_audit']}))

if __name__=='__main__':
    main()
