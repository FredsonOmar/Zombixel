"""Regression controls for imported-box proof and finite triangle ray clipping."""
import hashlib
import importlib.util
from pathlib import Path
import bpy

root = Path(__file__).resolve().parents[3]
path = root / 'output/public-bicycle-repair-stand/repair_a.glb'
assert hashlib.sha256(path.read_bytes()).hexdigest() == 'eba1956abf1ed41c99071e8e036c1cb883d462434cadbcae5df8a484e68d997f'
spec = importlib.util.spec_from_file_location('validator', Path(__file__).with_name('validate_exported_geometry.py'))
v = importlib.util.module_from_spec(spec); spec.loader.exec_module(v); v.guard()
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(path)); bpy.context.view_layer.update()
obj = bpy.data.objects['cap_left']
v.box_proof(obj)
# Reject an open shell, then a triangle with reversed winding, on temporary copies.
for mode in ('missing_triangle', 'reversed_triangle'):
    original = obj.data
    mesh = original.copy(); obj.data = mesh
    vertices = [tuple(x.co) for x in mesh.vertices]
    triangles = [list(t.vertices) for t in mesh.loop_triangles]
    if mode == 'missing_triangle': triangles.pop()
    else: triangles[0].reverse()
    mesh.clear_geometry(); mesh.from_pydata(vertices, [], triangles); mesh.update()
    try:
        v.box_proof(obj)
    except ValueError as exc:
        print('EXPECTED_RED', mode, str(exc))
    else:
        raise AssertionError(mode + ' was accepted')
    finally:
        obj.data = original; bpy.data.meshes.remove(mesh)
# Infinite supporting plane intersects both rays; only one is inside triangle.
parts = [{'box': {'name':'sample'}, 'triangles': [((0,0,0),(1,0,0),(0,1,0))]}]
assert v.first_hit(parts, (.2,.2,1), (0,0,-1), 2)[1] == 'sample'
assert v.first_hit(parts, (.9,.9,1), (0,0,-1), 2) is None
print('PASS box controls and clipped triangle ray')
