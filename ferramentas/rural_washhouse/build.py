"""Open-air communal washstand, authored locally with Mixar/bpy."""
from pathlib import Path
import hashlib, json, math, sys
import struct, tempfile

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OWNER = 'bus-guardhouse-dock-gantry-continuous'

def repair_exported_tangent_handedness(path):
    """Derive glTF W from exported UVs; reject inconsistent shared vertices."""
    from mathutils import Vector
    raw = bytearray(path.read_bytes())
    json_len, kind = struct.unpack_from('<I4s', raw, 12)
    if kind != b'JSON': raise ValueError('unexpected GLB JSON chunk')
    doc = json.loads(raw[20:20 + json_len])
    bin_header = 20 + json_len
    _, kind = struct.unpack_from('<I4s', raw, bin_header)
    if kind != b'BIN\x00': raise ValueError('unexpected GLB binary chunk')
    base = bin_header + 8
    def access(index, fmt, components):
        a = doc['accessors'][index]; v = doc['bufferViews'][a['bufferView']]
        if a.get('sparse') or v.get('buffer', 0) != 0: raise ValueError('unsupported accessor')
        size = struct.calcsize('<' + fmt * components)
        stride = v.get('byteStride', size)
        start = base + v.get('byteOffset', 0) + a.get('byteOffset', 0)
        return a, [start + i * stride for i in range(a['count'])]
    before = {'vertices': 0, 'mismatched_w': 0}
    for mesh in doc['meshes']:
        for primitive in mesh['primitives']:
            attrs = primitive['attributes']
            arrays = []
            for key, count in [('POSITION', 3), ('NORMAL', 3), ('TEXCOORD_0', 2), ('TANGENT', 4)]:
                a, offsets = access(attrs[key], 'f', count)
                if a['componentType'] != 5126: raise ValueError('non-float vertex attribute')
                arrays.append((offsets, [struct.unpack_from('<' + 'f'*count, raw, off) for off in offsets]))
            positions, normals, uvs, tangents = [entry[1] for entry in arrays]
            if len({len(v) for v in (positions, normals, uvs, tangents)}) != 1:
                raise ValueError('attribute count mismatch')
            for p, n, uv, tangent in zip(positions, normals, uvs, tangents):
                if not all(math.isfinite(v) for values in (p, n, uv, tangent) for v in values):
                    raise ValueError('nonfinite exported basis')
                normal, direction = Vector(n), Vector(tangent[:3])
                if (abs(normal.length-1) >= .01 or abs(direction.length-1) >= .01
                    or abs(normal.dot(direction)) >= .01 or abs(abs(tangent[3])-1) >= 1e-5):
                    raise ValueError('invalid exported basis')
            idx = doc['accessors'][primitive['indices']]
            fmt = {5121:'B', 5123:'H', 5125:'I'}[idx['componentType']]
            _, offsets = access(primitive['indices'], fmt, 1)
            indices = [struct.unpack_from('<' + fmt, raw, off)[0] for off in offsets]
            if primitive.get('mode', 4) != 4 or len(indices) % 3 or any(i >= len(positions) for i in indices):
                raise ValueError('invalid triangle indices')
            signs = {}
            for start in range(0, len(indices), 3):
                i, j, k = indices[start:start+3]
                e1, e2 = Vector(positions[j])-Vector(positions[i]), Vector(positions[k])-Vector(positions[i])
                d1, d2 = Vector(uvs[j])-Vector(uvs[i]), Vector(uvs[k])-Vector(uvs[i])
                det = d1.x*d2.y-d1.y*d2.x
                if abs(det) < 1e-14: raise ValueError('degenerate exported UV')
                t = (e1*d2.y-e2*d1.y)/det; b = (e2*d1.x-e1*d2.x)/det
                for n in (i,j,k):
                    normal, tangent = Vector(normals[n]), Vector(tangents[n][:3])
                    projected = t-normal*normal.dot(t)
                    if projected.length < 1e-12 or projected.normalized().dot(tangent) < .98:
                        raise ValueError('exported tangent direction mismatch')
                    handed = normal.cross(tangent).dot(b)
                    if abs(handed) < 1e-12: raise ValueError('degenerate bitangent')
                    sign = 1.0 if handed > 0 else -1.0
                    if n in signs and signs[n] != sign: raise ValueError('inconsistent shared tangent')
                    signs[n] = sign
            for n, sign in signs.items():
                before['vertices'] += 1
                before['mismatched_w'] += tangents[n][3] != sign
                struct.pack_into('<f', raw, arrays[3][0][n] + 12, sign)
    path.write_bytes(raw)
    return before

def main():
    claim = json.loads((HERE / 'ownership.json').read_text(encoding='utf-8'))
    if claim.get('asset_id') != 'rural_washhouse' or claim.get('owner') != OWNER or claim.get('status') not in ('reserved', 'delivered_pending_visual_review'):
        raise ValueError('Foreign, released or invalid claim')
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if len(args) != 1 or args[0] not in ('round-a', 'round-b'):
        raise ValueError('Expected -- round-a or -- round-b')
    import bpy
    from mathutils import Vector
    model = ROOT / 'output' / 'rural-washhouse' / args[0] / 'lavadouro_comunitario.glb'
    model.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    def mat(name, color, metallic=0, rough=.8):
        m = bpy.data.materials.new(name); m.diffuse_color = (*color, 1); m.use_nodes = True
        p = m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value = (*color, 1); p.inputs['Metallic'].default_value = metallic; p.inputs['Roughness'].default_value = rough
        return m
    concrete = mat('Concreto cinza', (.47,.48,.44)); edge = mat('Concreto bordas', (.57,.57,.52)); paving = mat('Piso cimentado', (.35,.36,.33)); metal = mat('Metal torneiras', (.42,.44,.42), .8, .3); dark = mat('Ralos escuros', (.12,.13,.12), .4, .6)
    def box(name, loc, size, material, rotation=None):
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o=bpy.context.object; o.name=name; o.dimensions=size
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        if rotation: o.rotation_euler=rotation
        o.data.materials.append(material); return o
    def rod(name, a, b, radius, material):
        a,b=Vector(a),Vector(b); d=b-a
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=radius, depth=d.length, location=(a+b)/2)
        o=bpy.context.object; o.name=name; o.rotation_euler=d.to_track_quat('Z','Y').to_euler(); o.data.materials.append(material)
    # Slab and four independent supported stations. Front is negative Y.
    box('Piso', (0,0,.06), (4.5,1.75,.12), paving)
    for x in (-1.65,-.55,.55,1.65):
        for y in (-.42,.40): box('Pé concreto', (x,y,.38), (.14,.14,.52), concrete)
        box('Travessa de apoio', (x,0,.70), (.17,1.06,.12), concrete)
        # Solid bottom and separate walls leave an actual open dry cavity.
        box('Fundo tanque', (x,-.05,.805), (.99,1.0,.09), concrete)
        for dx in (-.455,.455): box('Lateral tanque', (x+dx,-.05,.975), (.08,1.0,.25), concrete)
        for y in (-.51,.41): box('Frente ou fundo tanque', (x,y,.975), (.83,.08,.25), concrete)
        # Solid wedge seated on the basin floor, rising to the back rim.
        board_y=.23; angle=math.radians(20)
        low_y, high_y = .035, .425
        bottom = .85
        low_top = 1.10 - (high_y-low_y)*math.tan(angle)
        verts = [(x+dx,y,z) for dx in (-.395,.395) for y,z in
                 ((low_y,bottom),(high_y,bottom),(high_y,1.10),(low_y,low_top))]
        faces = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
        mesh=bpy.data.meshes.new('Esfregador cunha'); mesh.from_pydata(verts, [], faces); mesh.update()
        board=bpy.data.objects.new('Esfregador inclinado', mesh); bpy.context.collection.objects.link(board); mesh.materials.append(edge)
        board_z=(low_top+1.10)/2
        for j in range(7):
            yy=-.15+j*.05
            # Offset the ribs above the rotated board face.
            box('Nervura esfregador', (x,board_y+yy*math.cos(angle)-.027*math.sin(angle),board_z+yy*math.sin(angle)+.027*math.cos(angle)), (.75,.016,.012), concrete, (angle,0,0))
        # Drain disk rests slightly above the basin floor.
        rod('Ralo seco', (x,-.30,.851), (x,-.30,.856), .047, dark)
        # Wall-mounted gooseneck represented as short linked metal segments.
        rod('Torneira suporte', (x,.54,1.33), (x,.45,1.33), .026, metal)
        rod('Torneira bico', (x,.45,1.33), (x,.32,1.33), .026, metal)
        rod('Torneira saída', (x,.32,1.33), (x,.32,1.265), .026, metal)
        rod('Registro haste', (x,.49,1.33), (x,.49,1.40), .018, metal)
        rod('Registro cruzeta', (x-.055,.49,1.40), (x+.055,.49,1.40), .012, metal)
    box('Backsplash comum', (0,.57,(.12+1.425)/2), (4.38,.10,1.425-.12), concrete)
    box('Coroamento backsplash', (0,.57,1.438), (4.42,.14,.026), edge)
    # Triangulate before tangent generation (the cylinder caps are n-gons).
    # Each flat face gets a nonsingular local planar UV projection.
    import bmesh
    for obj in (o for o in bpy.context.scene.objects if o.type == 'MESH'):
        mesh = obj.data
        bm = bmesh.new(); bm.from_mesh(mesh)
        bmesh.ops.triangulate(bm, faces=list(bm.faces))
        bm.to_mesh(mesh); bm.free(); mesh.update()
        uv = mesh.uv_layers.active or mesh.uv_layers.new(name='UVMap')
        for face in mesh.polygons:
            drop = max(range(3), key=lambda i: abs(face.normal[i]))
            axes = [i for i in range(3) if i != drop]
            for loop_index in face.loop_indices:
                co = mesh.vertices[mesh.loops[loop_index].vertex_index].co
                uv.data[loop_index].uv = (co[axes[0]], co[axes[1]])
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='SELECT')
    raw_model = model.with_name(model.stem + '.raw.glb')
    bpy.ops.export_scene.gltf(filepath=str(raw_model), export_format='GLB', export_yup=True, export_apply=True, export_tangents=True)
    original = raw_model.read_bytes()
    with tempfile.TemporaryDirectory() as temp:
        candidate = Path(temp) / 'candidate.glb'
        candidate.write_bytes(original)
        before = repair_exported_tangent_handedness(candidate)
        corrected = candidate.read_bytes()
        after = repair_exported_tangent_handedness(candidate)
        if after['mismatched_w'] or candidate.read_bytes() != corrected or raw_model.read_bytes() != original:
            raise ValueError('tangent correction failed validation or idempotence')
    model.write_bytes(corrected)
    report = {'raw_sha256': hashlib.sha256(original).hexdigest(), 'corrected_sha256': hashlib.sha256(corrected).hexdigest(), 'before': before, 'after': after, 'idempotent': True}
    model.with_name(model.stem + '.tangents.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    objs=[o for o in bpy.context.scene.objects if o.type=='MESH']
    meta={'id':'rural_washhouse','owner':OWNER,'label':'Lavadouro comunitário','sha256':hashlib.sha256(model.read_bytes()).hexdigest(),'meshes':len(objs),'triangles':sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in objs),'materials':len({m.name for o in objs for m in o.data.materials}),'sources':[],'recipe_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'visual_approval':False,'method':'geometria original local Mixar/bpy; materiais analíticos','scope':'estrutura aberta, quatro tanques secos e torneiras cosméticas; sem teto, água ou gameplay'}
    model.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('RURAL_WASHHOUSE',json.dumps(meta,ensure_ascii=False))

if __name__ == '__main__': main()
