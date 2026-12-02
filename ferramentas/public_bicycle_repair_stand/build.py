"""Build one static bicycle repair stand GLB with Mixar/Blender, in metres.

Usage: mixar --background --factory-startup --python build.py -- repair_a.glb
Only repair_a.glb and repair_b.glb in the claimed output directory are allowed.
The two names produce identical geometry, for byte-reproducibility checks.
"""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
CLAIM = ROOT / 'ferramentas/public_bicycle_repair_stand/ownership.json'
OUTPUT = ROOT / 'output/public-bicycle-repair-stand'
OWNER = 'fountain-follow-on-bicycle-repair'
ID = 'public_bicycle_repair_stand'
NAMES = ('repair_a.glb', 'repair_b.glb')

# Load the source beside this builder, without creating bytecode files.
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import geometry


def target_path(name):
    """Check claim and destination before performing any filesystem write."""
    claim = json.loads(CLAIM.read_text(encoding='utf-8'))
    if claim.get('id') != ID or claim.get('owner') != OWNER:
        raise RuntimeError('ownership mismatch')
    if name not in NAMES:
        raise ValueError('expected repair_a.glb or repair_b.glb')
    expected = ROOT.resolve() / 'output' / 'public-bicycle-repair-stand'
    if OUTPUT.resolve() != expected or OUTPUT.is_symlink():
        raise RuntimeError('output directory escapes its owned location')
    target = OUTPUT / name
    if target.is_symlink() or target.resolve().parent != expected:
        raise RuntimeError('output file escapes its owned location')
    return target


def build(name):
    target = target_path(name)
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    materials = {}
    for key, color, metallic, roughness in (
        ('concrete', (.34, .34, .32, 1), 0, .9),
        ('metal', (.31, .34, .35, 1), .65, .68),
        ('rubber', (.045, .05, .052, 1), .05, .85),
    ):
        material = bpy.data.materials.new(key)
        material.diffuse_color = color
        material.use_nodes = True
        shader = material.node_tree.nodes['Principled BSDF']
        shader.inputs['Base Color'].default_value = color
        shader.inputs['Metallic'].default_value = metallic
        shader.inputs['Roughness'].default_value = roughness
        materials[key] = material
    for piece in geometry.pieces():
        part, mat = piece['name'], piece['material']
        verts, faces = geometry.box_mesh(piece)
        mesh = bpy.data.meshes.new(part)
        mesh.from_pydata(verts, [], faces)
        mesh.update()
        obj = bpy.data.objects.new(part, mesh)
        bpy.context.scene.collection.objects.link(obj)
        mesh.materials.append(materials[mat])
    # Revalidate just before the only output write.
    target = target_path(name)
    if not OUTPUT.is_dir():
        raise RuntimeError('owned output directory must already exist')
    bpy.ops.export_scene.gltf(filepath=str(target), export_format='GLB',
        export_texcoords=False, export_normals=True, export_materials='EXPORT',
        export_yup=True)
    print('EXPORTED', target)


if __name__ == '__main__':
    if '--' not in sys.argv:
        raise SystemExit('expected -- repair_a.glb or -- repair_b.glb')
    args = sys.argv[sys.argv.index('--') + 1:]
    if len(args) != 1:
        raise SystemExit('expected exactly one output filename')
    build(args[0])
