"""Original analytical industrial skip. Run only via Mixar background Python."""
import bpy, bmesh, json, hashlib, argparse, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
STAGE = (ROOT / 'output/industrial-open-skip/staging').resolve()
parser=argparse.ArgumentParser();parser.add_argument('--output',required=True)
OUT=Path(parser.parse_args(sys.argv[sys.argv.index('--')+1:]).output).resolve()
EXPECTED_TOKEN_SHA256 = '2232d0e8571fcdda1257fa5456caafde26816c4481031f3ef62f69c3632a3fde'

def guard():
    c = json.loads((HERE / 'ownership.json').read_text(encoding='utf8'))
    p = json.loads((HERE / 'production.json').read_text(encoding='utf8'))
    assert c['asset_id'] == p['asset_id'] == 'industrial_open_skip'
    assert c['owner'] == p['owner'] == 'fuel-market-urban-industrial-follow-on'
    assert c['status'] in ('reserved', 'visual_resource_delivered_human_engine_integration_pending')
    assert hashlib.sha256(c['token'].encode()).hexdigest() == EXPECTED_TOKEN_SHA256
    assert OUT.is_relative_to(STAGE) and OUT.suffix.lower()=='.glb'
    assert STAGE == (ROOT / 'output/industrial-open-skip/staging').resolve()

guard()
assert not OUT.exists(), 'Preserve existing raw GLB; refusing overwrite'
STAGE.mkdir(parents=True, exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)

def mat(name, color, metallic, roughness):
    m = bpy.data.materials.new(name); m.diffuse_color = (*color, 1); m.use_nodes = True
    s = m.node_tree.nodes.get('Principled BSDF')
    s.inputs['Base Color'].default_value = (*color, 1)
    s.inputs['Metallic'].default_value = metallic; s.inputs['Roughness'].default_value = roughness
    return m
paint = mat('Industrial muted blue steel', (.075, .19, .22), .72, .62)
steel = mat('Dark steel reinforcements', (.095, .105, .10), .83, .68)

def finish(obj, material):
    obj.data.materials.append(material)
    bm = bmesh.new(); bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    if bm.calc_volume(signed=True) < 0: bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
    assert bm.calc_volume(signed=True) > 0, obj.name
    bm.to_mesh(obj.data); bm.free(); obj.data.update()
    bpy.ops.object.select_all(action='DESELECT'); obj.select_set(True); bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.cube_project(cube_size=2); bpy.ops.object.mode_set(mode='OBJECT')
    obj.select_set(False)

def mesh(name, vertices, faces, material):
    data=bpy.data.meshes.new(name); data.from_pydata(vertices, [], faces); data.update()
    obj=bpy.data.objects.new(name,data); bpy.context.collection.objects.link(obj); finish(obj,material); return obj

def box(name, center, dims, material):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center); o=bpy.context.object; o.name=name; o.dimensions=dims
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); finish(o,material); return o

def rect(x,y,z): return [(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
# Four rings: bottom exterior, top exterior, top interior and interior floor.
# A single manifold shell joins sloped walls and closed floor without corner overlap.
rings=[rect(1.43,.62,.18),rect(1.69,.84,1.42),rect(1.61,.76,1.42),rect(1.35,.54,.26)]
v=sum(rings,[]); faces=[(3,2,1,0), (12,13,14,15)]
for layer in range(3):
    for i in range(4):
        j=(i+1)%4; faces.append((4*layer+i,4*layer+j,4*(layer+1)+j,4*(layer+1)+i))
mesh('One_piece_tapered_open_shell',v,faces,paint)
# Upper rim as a continuous mitred ring. Bottom rests on the shell's top face.
a=rect(1.72,.87,1.42)+rect(1.72,.87,1.49)+rect(1.59,.74,1.49)+rect(1.59,.74,1.42)
f=[]
for k in range(4):
    for i in range(4):
        j=(i+1)%4; f.append((4*k+i,4*k+j,4*((k+1)%4)+j,4*((k+1)%4)+i))
mesh('Continuous_mitred_top_rim',a,f,steel)
for i,y in enumerate((-.41,.41)):
    box('Grounded_longitudinal_skid_%d'%i,(0,y,.09),(2.75,.18,.18),steel)
# Butt-mounted exterior pieces share the exported wall plane, not its volume.
def outer_piece(name,side,x,z0,z1,width,depth):
    y0=.62+(z0-.18)*.22/1.24; y1=.62+(z1-.18)*.22/1.24
    verts=[(x+dx,side*(y+dy),z) for dx in (-width/2,width/2) for y,z in ((y0,z0),(y1,z1)) for dy in (0,depth)]
    fs=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    mesh(name,verts,fs,steel)
for side in (-1,1):
    for i,x in enumerate((-.92,0,.92)):
        outer_piece('Side_stiffener_%s_%d'%(side,i),side,x,.26,1.40,.09,.05)
    # Decorative solid tabs, not holes or functional lifting engineering.
    for x in (-1.05,1.05):
        outer_piece('Solid_cosmetic_lug_%s_%s'%(side,x),side,x,1.16,1.38,.16,.13)

guard()
bpy.ops.export_scene.gltf(filepath=str(OUT),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
assert OUT.is_file() and OUT.stat().st_size > 0
guard()
meta={'asset_id':'industrial_open_skip','method':'Original local scripted Mixar/bpy; analytic metallic-roughness materials; no external generation', 'sources':[], 'raw_sha256':hashlib.sha256(OUT.read_bytes()).hexdigest(), 'status':'partial_raw_not_published'}
OUT.with_suffix('.build.json').write_text(json.dumps(meta,indent=2)+'\n',encoding='utf8')
print('Raw GLB and method metadata created')
