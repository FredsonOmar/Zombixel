"""Run with Mixar -b --factory-startup --python-exit-code 5 --python this_file."""
import os
import sys
import tempfile
from pathlib import Path
import bpy
from mathutils import Matrix
sys.path.insert(0, str(Path(__file__).resolve().parent))
import normal_audit as audit


def clear():
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)


def cube(name, inverted=False, missing_cap=False):
    bpy.ops.mesh.primitive_cube_add(); ob = bpy.context.object; ob.name = name
    if inverted or missing_cap:
        import bmesh
        bm = bmesh.new(); bm.from_mesh(ob.data)
        if missing_cap:
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z > .9], context='FACES')
        if inverted: bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
        bm.to_mesh(ob.data); bm.free(); ob.data.update()
    return ob


def export(path):
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB')


def run():
    # Mixar's scratch location is provided by the host, never system temp.
    with tempfile.TemporaryDirectory(dir=os.environ['TMPDIR']) as tmp:
        path = Path(tmp)/'fixture.glb'
        clear(); rock = cube('rock_left'); rock.location = (4, 3, 2); rock.scale = (2, .5, 1.3)
        parent = bpy.data.objects.new('parent', None); bpy.context.collection.objects.link(parent)
        parent.matrix_world = Matrix.Translation((30, -20, 12)) @ Matrix.Rotation(.4, 4, 'Z')
        rock.parent = parent
        cube('floor').location.x = -4
        export(path); good = audit.audit_file(path)
        assert good['pass'], good
        assert {o['name'] for o in good['objects']} == {'rock_left','floor'}, good
        assert all(len(o['components']) == 1 and o['components'][0]['signed_volume'] > 0 for o in good['objects'])
        print('PASS transformed, UV-split GLB and all objects')
        clear(); cube('rock_rear', inverted=True); export(path); inv = audit.audit_file(path)
        assert not inv['pass'] and inv['objects'][0]['components'][0]['signed_volume'] < 0, inv
        assert inv['objects'][0]['components'][0]['non_two_sided_edges'] == 0
        print('PASS inverted closed rock rejected by volume')
        clear(); cube('rock_ceiling', missing_cap=True); export(path); hole = audit.audit_file(path)
        assert not hole['pass'] and hole['objects'][0]['components'][0]['non_two_sided_edges'] > 0, hole
        print('PASS missing cap rejected')
        # Two separate closed shells in one object: the negative one must not
        # hide behind the positive shell's larger total volume.
        clear(); a = cube('mixed'); a.scale = (2,2,2); b = cube('other', inverted=True); b.location.x = 7
        bpy.ops.object.select_all(action='SELECT'); bpy.context.view_layer.objects.active = a; bpy.ops.object.join()
        export(path); mixed = audit.audit_file(path)
        comps = mixed['objects'][0]['components']
        assert not mixed['pass'] and len(comps) == 2 and any(c['signed_volume'] < 0 for c in comps), mixed
        print('PASS mixed disconnected shells rejected')
        tris = [(((0,0,0),(1,0,0),(0,1,0)), ((0,0,-1),)*3)]
        assert audit.audit_triangles(tris)['bad_corner_normals'] == 3
        print('PASS corner-normal mismatch rejected')


if __name__ == '__main__': run()
