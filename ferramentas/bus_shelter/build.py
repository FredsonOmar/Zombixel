"""Original bus shelter exterior. Mixar/bpy scripted art, not GUI modeling."""
from pathlib import Path
import hashlib
import json
import math
ROOT = Path(__file__).resolve().parents[2]
ASSET = ROOT / 'assets/environment_3d/bus_shelter/ponto_onibus.glb'


def main():
    import bpy
    from mathutils import Vector
    ASSET.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    records = {a['asset_id']: a for a in json.loads((ROOT / 'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf-8'))['assets']}
    sources = []

    def material(name, color, metal=0, rough=.75, source=None):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        m.diffuse_color = (*color, 1)
        bs = m.node_tree.nodes.get('Principled BSDF')
        bs.inputs['Base Color'].default_value = (*color, 1)
        bs.inputs['Metallic'].default_value = metal
        bs.inputs['Roughness'].default_value = rough
        if source:
            for role, slot in [('diffuse', 'Base Color'), ('roughness', 'Roughness'), ('normal_opengl', None)]:
                record = records[source]['maps'][role]
                path = ROOT / record['path']
                digest = hashlib.sha256(path.read_bytes()).hexdigest()
                if digest != record['sha256']:
                    raise ValueError('PBR source changed: ' + str(path))
                sources.append({'path': record['path'], 'sha256': digest, 'role': role, 'license': records[source]['license'], 'asset_page': records[source]['asset_page'], 'authors': records[source]['authors']})
                node = m.node_tree.nodes.new('ShaderNodeTexImage')
                node.image = bpy.data.images.load(str(path), check_existing=True)
                node.image.colorspace_settings.name = 'sRGB' if role == 'diffuse' else 'Non-Color'
                if slot:
                    m.node_tree.links.new(node.outputs['Color'], bs.inputs[slot])
                else:
                    normal = m.node_tree.nodes.new('ShaderNodeNormalMap')
                    normal.inputs['Strength'].default_value = .25
                    m.node_tree.links.new(node.outputs['Color'], normal.inputs['Color'])
                    m.node_tree.links.new(normal.outputs['Normal'], bs.inputs['Normal'])
        return m

    concrete = material('Concreto gasto PBR', (.5, .5, .5), source='concrete_floor_worn_001')
    wood = material('Madeira PBR sem marca', (.4, .3, .2), source='wood_planks')
    steel = material('Estrutura grafite fosca', (.055, .075, .072), .65, .52)
    roof = material('Chapa verde cinza', (.14, .20, .18), .55, .6)
    bolt = material('Aço galvanizado', (.32, .35, .34), .82, .43)
    glass = material('Vidro fumê transparente', (.19, .30, .31), 0, .16)
    shader = glass.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Transmission Weight'].default_value = .85
    shader.inputs['IOR'].default_value = 1.45
    shader.inputs['Alpha'].default_value = .28
    glass.diffuse_color = (.19, .30, .31, .28)
    glass.surface_render_method = 'DITHERED'
    sign = material('Placa neutra sem texto', (.58, .64, .57), .1, .65)

    def box(name, loc, size, mat, bevel=.008):
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
        ob = bpy.context.object
        ob.name = name
        ob.dimensions = size
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        ob.data.materials.append(mat)
        if bevel:
            mod = ob.modifiers.new('Arestas físicas discretas', 'BEVEL')
            mod.width = min(bevel, min(size) / 4)
            mod.segments = 2
            bpy.context.view_layer.objects.active = ob
            bpy.ops.object.modifier_apply(modifier=mod.name)
        return ob

    def rod(name, start, end, radius, mat):
        a, b = Vector(start), Vector(end)
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=radius, depth=(b-a).length, location=(a+b)/2)
        ob = bpy.context.object
        ob.name = name
        ob.rotation_euler = (b-a).to_track_quat('Z', 'Y').to_euler()
        ob.data.materials.append(mat)
        return ob

    box('Base de implantação', (0, 0, .08), (6.6, 3.2, .16), concrete, .025)
    # Four posts with footplates and visible anchor heads.
    for x in (-2.85, 2.85):
        for y in (-1.05, 1.05):
            box('Coluna', (x, y, 1.51), (.095, .095, 2.7), steel)
            box('Chapa de ancoragem', (x, y, .18), (.25, .25, .04), bolt)
            for dx in (-.085, .085):
                for dy in (-.085, .085):
                    rod('Cabeça de chumbador', (x+dx, y+dy, .20), (x+dx, y+dy, .224), .016, bolt)
        box('Travessa lateral cobertura', (x, 0, 2.82), (.10, 2.85, .13), steel)
    for y in (-1.32, 1.32):
        box('Viga longitudinal', (0, y, 2.84), (6.3, .10, .13), steel)
    # One continuous cambered roof shell, including perimeter and underside.
    verts, faces = [], []
    count = 24
    for i in range(count+1):
        y = -1.5 + i*3/count
        z = 2.94 + .16*(1-(y/1.5)**2)
        verts.extend([(-3.2,y,z),(3.2,y,z),(-3.2,y,z-.055),(3.2,y,z-.055)])
    for i in range(count):
        a, b = 4*i, 4*(i+1)
        faces.extend([(a,a+1,b+1,b),(a+2,b+2,b+3,a+3),(a,b,b+2,a+2),(a+1,a+3,b+3,b+1)])
    faces.extend([(0,2,3,1),(4*count,4*count+1,4*count+3,4*count+2)])
    mesh = bpy.data.meshes.new('Cobertura curva contínua')
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    ob = bpy.data.objects.new('Cobertura curva', mesh)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(roof)
    # Real rear and short side panes: no glass across entrance.
    for left, right in [(-2.76,-.96),(-.90,.90),(.96,2.76)]:
        mid = (left+right)/2
        box('Painel de vidro traseiro', (mid,1.065,1.49), (right-left,.014,2.24), glass, 0)
        for z in (.34,2.65):
            box('Perfil horizontal vidro', (mid,1.065,z), (right-left,.045,.045), steel)
    for x in (-.93,.93):
        box('Montante traseiro', (x,1.065,1.49), (.045,.06,2.36), steel)
    for x in (-2.85,2.85):
        box('Vidro retorno lateral', (x,.40,1.49), (.014,1.20,2.24), glass, 0)
        for z in (.34,2.65):
            box('Perfil lateral vidro', (x,.40,z), (.045,1.28,.045), steel)
        box('Montante retorno', (x,-.22,1.49), (.05,.05,2.36), steel)
    # Bench slats supported on two steel frames; rear does not float.
    for x in (-1.65,1.65):
        box('Pé banco', (x,.53,.37), (.075,.08,.42), steel)
        box('Apoio assento', (x,.5,.55), (.08,.64,.075), steel)
        box('Suporte encosto', (x,.82,.78), (.07,.07,.61), steel)
        box('Base pé banco', (x,.53,.18), (.22,.24,.04), bolt)
    for y in (.28,.45,.62,.79):
        box('Ripa assento', (0,y,.605), (4.35,.14,.055), wood, .01)
    for z in (.83,1.01):
        box('Ripa encosto', (0,.845,z), (4.35,.055,.14), wood, .01)
    # Gutter has an open U cross section, drain at right rear.
    for y in (1.45,1.60):
        box('Borda calha', (0,y,2.90), (6.4,.025,.13), steel, .003)
    box('Fundo calha', (0,1.525,2.845), (6.4,.15,.025), steel, .003)
    rod('Ligação drenagem', (2.88,1.53,2.85),(2.88,1.22,2.72), .032, steel)
    rod('Descida pluvial', (2.88,1.22,2.74),(2.88,1.22,.25), .032, steel)
    rod('Saída pluvial', (2.88,1.22,.25),(2.88,1.43,.18), .032, steel)
    box('Placa neutra sem inscrição', (-2.85,-1.08,2.36), (.37,.04,.48), sign)
    bpy.context.view_layer.update()
    for ob in [o for o in bpy.context.scene.objects if o.type == 'MESH']:
        # glTF tangent calculation cannot handle the cylinders' n-gon caps.
        # Triangulate explicitly rather than silently exporting without tangents.
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.triangulate(bm, faces=list(bm.faces))
        bm.to_mesh(ob.data)
        bm.free()
        ob.data.update()
        uv = ob.data.uv_layers.active or ob.data.uv_layers.new(name='UVMap')
        scale = 2.0 if ob.active_material == concrete else 1.0
        for face in ob.data.polygons:
            n = (ob.matrix_world.to_3x3() @ face.normal).normalized()
            for index in face.loop_indices:
                p = ob.matrix_world @ ob.data.vertices[ob.data.loops[index].vertex_index].co
                uv.data[index].uv = (p.x/scale,p.y/scale) if abs(n.z)>.6 else ((p.x/scale,p.z/scale) if abs(n.y)>.6 else (p.y/scale,p.z/scale))
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=str(ASSET), export_format='GLB', export_tangents=True, export_yup=True, export_apply=True)
    objects = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    points = [o.matrix_world @ Vector(c) for o in objects for c in o.bound_box]
    meta = {'label':'Abrigo de ponto de ônibus', 'sha256':hashlib.sha256(ASSET.read_bytes()).hexdigest(), 'meshes':len(objects), 'triangles':sum(len(f.vertices)-2 for o in objects for f in o.data.polygons), 'bounds_z_up':[[min(p[i] for p in points) for i in range(3)],[max(p[i] for p in points) for i in range(3)]], 'method':'geometria original local por script Mixar/bpy', 'scope':'estudo visual sem colisões, navegação, LOD ou integração', 'dimensions':'propostas artísticas em metros', 'sources':list({s['path']:s for s in sources}.values()), 'visual_approval':False}
    ASSET.with_suffix('.asset.json').write_text(json.dumps(meta, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print('BUS_SHELTER', json.dumps(meta, ensure_ascii=False))


if __name__ == '__main__':
    main()
