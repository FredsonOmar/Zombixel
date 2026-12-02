"""Original nursing workroom. Local Mixar/bpy recipe; import is inert.
Run with Mixar -b --factory-startup --python-exit-code 5 --python this_file.
All dimensions are artistic proposals, not architectural/clinical specifications.
"""
from pathlib import Path
import hashlib
import json
import math

ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT / 'assets/environment_3d/hospital_nursing_station/hospital_nursing_station.glb'


def main():
    import bpy
    from mathutils import Vector

    MODEL.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    records = {r['asset_id']: r for r in json.loads((ROOT / 'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf-8'))['assets']}
    sources = {}

    def mat(name, color, roughness=.7, metal=0, source=None):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        m.diffuse_color = (*color, 1)
        bs = m.node_tree.nodes.get('Principled BSDF')
        bs.inputs['Base Color'].default_value = (*color, 1)
        bs.inputs['Roughness'].default_value = roughness
        bs.inputs['Metallic'].default_value = metal
        if source:
            for role, slot, space in [('diffuse', 'Base Color', 'sRGB'), ('normal_opengl', None, 'Non-Color'), ('roughness', 'Roughness', 'Non-Color')]:
                row = records[source]['maps'][role]
                p = ROOT / row['path']
                digest = hashlib.sha256(p.read_bytes()).hexdigest()
                if digest != row['sha256']:
                    raise ValueError('PBR source drift: ' + str(p))
                sources[row['path']] = {'path': row['path'], 'sha256': digest, 'role': role, 'license': 'CC0-1.0 per project Poly Haven provenance'}
                tex = m.node_tree.nodes.new('ShaderNodeTexImage')
                tex.image = bpy.data.images.load(str(p), check_existing=True)
                tex.image.colorspace_settings.name = space
                if slot:
                    m.node_tree.links.new(tex.outputs['Color'], bs.inputs[slot])
                else:
                    normal = m.node_tree.nodes.new('ShaderNodeNormalMap')
                    normal.inputs['Strength'].default_value = .28
                    m.node_tree.links.new(tex.outputs['Color'], normal.inputs['Color'])
                    m.node_tree.links.new(normal.outputs['Normal'], bs.inputs['Normal'])
        return m

    plaster = mat('Mineral plaster PBR', (1, 1, 1), source='white_plaster_02')
    floor = mat('Concrete floor PBR', (1, 1, 1), source='concrete_floor_worn_001')
    cabinet = mat('Warm offwhite enamel', (.58, .61, .57), .65)
    blue = mat('Muted blue grey enamel', (.12, .23, .25), .62)
    counter = mat('Solid mineral worktop', (.37, .40, .37), .62)
    steel = mat('Satin steel', (.27, .30, .29), .42, .7)
    dark = mat('Dark polymer', (.024, .031, .034), .76)
    screen = mat('Unlit display', (.012, .019, .021), .3)
    paper = mat('Blank paper', (.70, .71, .65), .9)
    board = mat('Neutral board backing', (.19, .21, .18), .92)
    clip = mat('Clipboard fibre board', (.28, .20, .12), .92)

    def box(name, loc, dims, material, bevel=0):
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
        o = bpy.context.object
        o.name = name
        o.dimensions = dims
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        o.data.materials.append(material)
        if bevel:
            b = o.modifiers.new('Restrained edge radius', 'BEVEL')
            b.width = min(bevel, min(dims)*.35)
            b.segments = 3
            bpy.ops.object.modifier_apply(modifier=b.name)
        return o

    def rod(name, a, b, radius, material, sides=16):
        v = Vector(b)-Vector(a)
        bpy.ops.mesh.primitive_cylinder_add(vertices=sides, radius=radius, depth=v.length, location=(Vector(a)+Vector(b))/2)
        o = bpy.context.object
        o.name = name
        o.rotation_euler = v.to_track_quat('Z', 'Y').to_euler()
        o.data.materials.append(material)
        return o

    # Two real walls, two deliberately open edges and no ceiling for inspection.
    # Back wall butts against the left return without coplanar overlap.
    box('Room floor', (0, 0, -.10), (5.6, 4.2, .20), floor)
    box('Back wall', (.075, 2.025, 1.4), (5.45, .15, 2.8), plaster)
    box('Left wall', (-2.725, 0, 1.4), (.15, 4.2, 2.8), plaster)
    box('Back skirting', (.075, 1.941, .07), (5.40, .018, .14), blue)
    box('Left skirting', (-2.641, -.075, .07), (.018, 4.03, .14), blue)
    box('Left wall protection', (-2.615, -.15, .92), (.045, 3.8, .12), cabinet, .008)

    # A straight staff workbench, not the public-facing reception counter.
    # Two plinth-mounted cabinet blocks leave a knee well beneath the terminal.
    for label, x, width in [('left', -1.55, 1.30), ('right', 1.25, 1.70)]:
        box('Plinth '+label, (x, 1.49, .06), (width-.08, .53, .12), dark)
        box('Cabinet body '+label, (x, 1.50, .495), (width, .64, .75), cabinet, .012)
    box('Continuous worktop', (.05, 1.47, .91), (4.55, .80, .08), counter, .012)
    box('Back splash', (.05, 1.89, 1.01), (4.55, .055, .20), counter, .005)
    # Left doors, right three drawers plus a wider cabinet door.
    for x in (-1.86, -1.24):
        box('Lower cabinet door', (x, 1.168, .50), (.594, .035, .704), blue, .008)
        rod('Door pull', (x+.20, 1.127, .51), (x+.20, 1.127, .68), .009, steel)
    for z in (.245, .49, .735):
        box('Drawer front', (.83, 1.168, z), (.76, .035, .218), cabinet, .007)
        rod('Drawer handle', (.69, 1.127, z), (.97, 1.127, z), .009, steel)
    box('Right cabinet door', (1.66, 1.168, .50), (.80, .035, .704), blue, .008)
    rod('Right door pull', (1.35, 1.127, .51), (1.35, 1.127, .68), .009, steel)

    for i, x in enumerate((-1.50, -.20, 1.10)):
        box('Wall cabinet body '+str(i), (x, 1.745, 2.03), (1.20, .40, .72), cabinet, .01)
        for dx in (-.30, .30):
            box('Wall cabinet door', (x+dx, 1.526, 2.03), (.576, .035, .682), cabinet, .007)
            rod('Wall cabinet pull', (x+dx, 1.488, 1.79), (x+dx, 1.488, 1.94), .009, steel)
        box('Wall cabinet bottom trim', (x, 1.74, 1.651), (1.20, .40, .035), blue, .004)
    # Plausible passive socket housings, no electrical interaction implied.
    for x in (-.72, .55):
        box('Outlet plate', (x, 1.923, 1.28), (.20, .025, .11), cabinet, .007)
        for dx in (-.045, .045):
            for z in (1.264, 1.296):
                box('Outlet recess', (x+dx, 1.906, z), (.012, .008, .012), dark, .002)

    # Computer screen faces the open side; rigid support rests on worktop.
    box('Terminal base', (-.30, 1.51, .967), (.34, .24, .034), dark, .008)
    box('Terminal pedestal', (-.30, 1.56, 1.095), (.055, .055, .23), steel, .009)
    box('Terminal display frame', (-.30, 1.54, 1.36), (.64, .075, .39), dark, .018)
    box('Terminal display off', (-.30, 1.497, 1.36), (.584, .012, .333), screen, .004)
    box('Keyboard base', (-.30, 1.205, .965), (.48, .185, .03), dark, .008)
    for row in range(3):
        for col in range(11):
            box('Keyboard key', (-.507+col*.041, 1.147+row*.052, .985), (.032, .036, .012), cabinet, .002)
    box('Mouse', (.10, 1.22, .979), (.07, .11, .055), dark, .021)
    box('Computer unit', (-.40, 1.60, .275), (.23, .43, .55), dark, .016)
    box('Computer front panel', (-.40, 1.378, .275), (.19, .014, .49), steel, .008)
    for z in (.11, .16, .21):
        box('Computer vent', (-.40, 1.369, z), (.13, .006, .012), dark, .002)

    # Desk telephone with physical keys/handset and a seated cable, no brand.
    box('Phone base', (1.52, 1.42, 1.005), (.27, .28, .11), dark, .025)
    box('Phone handset bridge', (1.52, 1.49, 1.095), (.32, .065, .055), dark, .025)
    for x in (1.39, 1.65):
        box('Phone earpiece', (x, 1.49, 1.079), (.08, .12, .075), dark, .025)
    box('Phone unlit window', (1.52, 1.373, 1.066), (.15, .055, .012), screen, .003)
    for row in range(3):
        for col in range(3):
            box('Phone key', (1.465+col*.055, 1.29+row*.025, 1.064), (.035, .018, .012), cabinet, .002)
    # Curve is converted before export, preventing hidden non-mesh dependencies.
    curve = bpy.data.curves.new('Phone cord curve', 'CURVE')
    curve.dimensions = '3D'
    curve.bevel_depth = .0045
    curve.bevel_resolution = 2
    spline = curve.splines.new('POLY')
    points = []
    for i in range(81):
        t = i/80
        points.append((1.69+.16*t, 1.48+.025*math.sin(t*math.tau*8), 1.00+.025*math.cos(t*math.tau*8)))
    spline.points.add(len(points)-1)
    for p, co in zip(spline.points, points):
        p.co = (*co, 1)
    cord = bpy.data.objects.new('Phone coiled cord', curve)
    bpy.context.collection.objects.link(cord)
    cord.data.materials.append(dark)
    bpy.ops.object.select_all(action='DESELECT')
    cord.select_set(True)
    bpy.context.view_layer.objects.active = cord
    bpy.ops.object.convert(target='MESH')

    # Backing and clipboards sit on the INNER left wall; deliberately no data.
    box('Notice board', (-2.616, .05, 1.73), (.045, 1.74, .98), board, .012)
    for y in (-.82, .92):
        box('Board upright trim', (-2.58, y, 1.73), (.025, .028, .98), steel, .004)
    for z in (1.24, 2.22):
        box('Board horizontal trim', (-2.58, .05, z), (.025, 1.76, .028), steel, .004)
    for i, y in enumerate((-.48, .05, .58)):
        box('Clipboard '+str(i), (-2.576, y, 1.73), (.025, .36, .53), clip, .01)
        box('Blank sheet '+str(i), (-2.559, y, 1.71), (.008, .31, .43), paper, .002)
        box('Clipboard clip '+str(i), (-2.547, y, 1.965), (.025, .16, .045), steel, .007)

    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    # Triangulate before choosing the UV plane to avoid non-planar UV slivers.
    for o in meshes:
        bpy.context.view_layer.objects.active = o
        tri = o.modifiers.new('Export triangles', 'TRIANGULATE')
        bpy.ops.object.modifier_apply(modifier=tri.name)
        uv = o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
        tile = 2.0 if o.active_material == floor else 1.5
        for poly in o.data.polygons:
            n = (o.matrix_world.to_3x3() @ poly.normal).normalized()
            axis = max(range(3), key=lambda i: abs(n[i]))
            for li in poly.loop_indices:
                p = o.matrix_world @ o.data.vertices[o.data.loops[li].vertex_index].co
                uv.data[li].uv = (p.x/tile, p.y/tile) if axis == 2 else ((p.x/tile, p.z/tile) if axis == 1 else (p.y/tile, p.z/tile))
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=str(MODEL), export_format='GLB', export_tangents=True, export_yup=True, export_apply=True)
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    dims = [max(p[i] for p in pts)-min(p[i] for p in pts) for i in range(3)]
    meta = {'id': 'hospital_nursing_station', 'label': 'Sala de enfermagem', 'method': 'Original local script-authored Mixar/bpy geometry; no external generation', 'sha256': hashlib.sha256(MODEL.read_bytes()).hexdigest(), 'meshes': len(meshes), 'triangles': sum(len(o.data.polygons) for o in meshes), 'dimensions_m_artistic_mixar_xyz': dims, 'sources': list(sources.values()), 'scope': 'Static cutaway inspection; no medical simulation, patient, physics, navigation or gameplay integration', 'components': ['Room floor', 'Back wall', 'Left wall', 'Continuous worktop', 'Terminal display off', 'Phone base', 'Notice board']}
    MODEL.with_suffix('.asset.json').write_text(json.dumps(meta, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print('NURSING_MODEL', json.dumps({k: v for k, v in meta.items() if k != 'sources'}, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
