"""First local-only vertical checkpoint. Run Mixar -b -P build.py -- --output <staging/raw-a.glb>."""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STAGING = (ROOT / 'output/rural-hay-feeder/staging').resolve()
CLAIM = ROOT / 'ferramentas/rural_hay_feeder/ownership.json'
OWNER = 'fuel-market-urban-industrial-follow-on'
ASSET = 'rural_hay_feeder'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def guard(expected=None):
    data = json.loads(CLAIM.read_text(encoding='utf8'))
    if (data.get('asset_id') != ASSET or data.get('owner') != OWNER or
            not data.get('token') or data.get('status') not in
            ('reserved', 'visual_resource_delivered_human_engine_integration_pending')):
        raise RuntimeError('Ownership claim invalid; refusing production')
    identity = (data['asset_id'], data['owner'], data['token'])
    if expected is not None and identity != expected:
        raise RuntimeError('Ownership identity changed during build')
    return identity


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    opts = parser.parse_args(args)
    out = Path(opts.output).resolve()
    if out.parent != STAGING or out.suffix != '.glb':
        raise ValueError('Only this asset staging GLBs are authorized')
    meta = out.with_suffix('.build.json')
    if out.exists() or meta.exists():
        raise FileExistsError('Refusing to overwrite checkpoint')
    identity = guard()
    import bpy
    from mathutils import Vector
    records = json.loads((ROOT / 'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))
    rec = next(a for a in records['assets'] if a['asset_id'] == 'wood_planks')
    if rec['license'] != 'CC0-1.0':
        raise ValueError('Unexpected wood license')
    sources = []
    for role in ('diffuse', 'normal_opengl', 'roughness'):
        m = rec['maps'][role]; path = ROOT / m['path']; digest = sha(path)
        if digest != m['sha256']:
            raise ValueError('Source hash mismatch: ' + str(path))
        sources.append({'path': m['path'], 'sha256': digest, 'role': role,
                        'license': rec['license'], 'method': 'Unmodified Poly Haven source, UV interior strip'})
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    wood = bpy.data.materials.new('Madeira PBR'); wood.use_nodes = True
    n = wood.node_tree.nodes; links = wood.node_tree.links; bs = n.get('Principled BSDF')
    for item in sources:
        tex = n.new('ShaderNodeTexImage'); tex.image = bpy.data.images.load(str(ROOT / item['path']), check_existing=True)
        tex.image.colorspace_settings.name = 'sRGB' if item['role'] == 'diffuse' else 'Non-Color'
        if item['role'] == 'diffuse': links.new(tex.outputs['Color'], bs.inputs['Base Color'])
        elif item['role'] == 'roughness': links.new(tex.outputs['Color'], bs.inputs['Roughness'])
        else:
            normal = n.new('ShaderNodeNormalMap'); normal.inputs['Strength'].default_value = .45
            links.new(tex.outputs['Color'], normal.inputs['Color']); links.new(normal.outputs['Normal'], bs.inputs['Normal'])
    metal = bpy.data.materials.new('Metal analitico'); metal.use_nodes = True
    mb = metal.node_tree.nodes.get('Principled BSDF'); mb.inputs['Base Color'].default_value = (.13,.14,.13,1)
    mb.inputs['Metallic'].default_value = .8; mb.inputs['Roughness'].default_value = .65
    objects = []
    def prism(name, x0, x1, yz, material=wood):
        # Polygon in yz, extruded x. Convex by construction; CCW polygon.
        vertices = [(x,y,z) for x in (x0,x1) for y,z in yz]
        k = len(yz); faces = [tuple(reversed(range(k))), tuple(range(k,2*k))]
        faces += [(i,(i+1)%k,(i+1)%k+k,i+k) for i in range(k)]
        mesh = bpy.data.meshes.new(name); mesh.from_pydata(vertices, [], faces); mesh.update()
        obj = bpy.data.objects.new(name,mesh); bpy.context.collection.objects.link(obj); mesh.materials.append(material)
        # Recalculate outward normals and triangulate before UV generation.
        bpy.context.view_layer.objects.active = obj; obj.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT')
        tri = obj.modifiers.new('triangulate','TRIANGULATE'); bpy.ops.object.modifier_apply(modifier=tri.name)
        uv = mesh.uv_layers.new(name='UVMap')
        # Image grain is horizontal. For side faces, use X as grain on longitudinal
        # rails, and yz long axis as grain on short inclined boards.
        is_long = x1-x0 > .5
        edges=[Vector((0,b[0]-a[0],b[1]-a[1])) for a,b in zip(yz,yz[1:]+yz[:1])]
        direction = Vector((1,0,0)) if is_long else max(edges,key=lambda e:e.length).normalized()
        for poly in mesh.polygons:
            normal=poly.normal.normalized()
            grain=direction-normal*direction.dot(normal)
            if grain.length<1e-6:
                candidate=min((Vector((1,0,0)),Vector((0,1,0)),Vector((0,0,1))),key=lambda v:abs(v.dot(normal)))
                grain=candidate-normal*candidate.dot(normal)
            grain.normalize();across=normal.cross(grain).normalized()
            cross_values=[mesh.vertices[mesh.loops[li].vertex_index].co.dot(across) for li in poly.loop_indices]
            mid=(min(cross_values)+max(cross_values))/2
            width=max(max(cross_values)-min(cross_values),.2)
            for li in poly.loop_indices:
                p = mesh.vertices[mesh.loops[li].vertex_index].co
                a,b=p.dot(grain),p.dot(across)
                # Face-local basis cannot collapse thin end faces. V .68..72
                # stays within the inspected third photographed board.
                uv.data[li].uv = (.14 + .70*((a+1.5)/3), .70+.04*(b-mid)/width)
        obj.select_set(False); objects.append(obj)
        return obj
    def board(name,x0,x1,y0,z0,y1,z1,thick,material=wood):
        dy,dz=y1-y0,z1-z0; L=math.hypot(dy,dz); ny,nz=-dz/L*thick/2,dy/L*thick/2
        return prism(name,x0,x1,[(y0+ny,z0+nz),(y0-ny,z0-nz),(y1-ny,z1-nz),(y1+ny,z1+nz)],material)
    def rect(name,x0,x1,y0,y1,z0,z1,material=wood):
        return prism(name,x0,x1,[(y0,z0),(y1,z0),(y1,z1),(y0,z1)],material)
    # End frames: upright feet and crossbars butt to their inward sides.
    for end,x in enumerate((-1.10,1.10)):
        for s in (-1,1):
            rect('Quadro%d_pe%d'%(end,s),x-.06,x+.06,s*.50-.05,s*.50+.05,0,1.40)
        rect('Quadro%d_travessa'%end,x-.06,x+.06,-.45,.45,.40,.48)
    # Bottom board bears onto both crossbars. Slat horizontal lower caps
    # contact its top; upper caps contact rail undersides, no buried solids.
    rect('Tabua_inferior',-1.16,1.16,-.19,.19,.48,.56)
    for side in (-1,1):
        for i in range(12):
            x=-.99+i*.17
            prism('Ripa_%d_%02d'%(side,i),x,x+.10,[(side*.14,.56),(side*.175,.56),(side*.485,1.20),(side*.45,1.20)])
        rect('Trilho_superior_%d'%side,-1.04,1.04,side*.50-.05,side*.50+.05,1.20,1.32)
    # Analytical steel lower stringers butt to upright end frames.
    for s in (-1,1):
        rect('Longarina_base_%d'%s,-1.04,1.04,s*.50-.05,s*.50+.05,.18,.26,metal)
    guard(identity)
    STAGING.mkdir(parents=True,exist_ok=True)
    if out.exists() or meta.exists(): raise FileExistsError('Checkpoint appeared during build')
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
    guard(identity)
    pts=[o.matrix_world @ Vector(c) for o in objects for c in o.bound_box]
    dims=[max(p[i] for p in pts)-min(p[i] for p in pts) for i in range(3)]
    data={'asset_id':ASSET,'status':'partial_checkpoint_not_approved','sha256':sha(out),
          'method':'Original scripted local Mixar/bpy; no external generation', 'sources':sources,
          'dimensions_blender_xyz_m':dims,'meshes':len(objects),'triangles':sum(len(o.data.polygons) for o in objects),
          'uv':'Original 1024 source; face-projected long grain, V near .70 inside one photographed board; source unchanged',
          'limitations':['Artistic approximation, not livestock/load safety certified', 'No visual review or Godot import', 'Contact coverage and intersections not yet independently verified']}
    with meta.open('x',encoding='utf8') as f: json.dump(data,f,indent=2,ensure_ascii=False); f.write('\n')
    guard(identity)
    print('Checkpoint exported:',out,'sha256:',data['sha256'])


if __name__ == '__main__':
    main()
