"""Synthetic observer controls; optional Mixar GLB round trip under TMPDIR."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import geometry


def box(x0, x1, y0, y1, z0, z1):
    p = [(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),
         (x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
    return [tuple(p[i] for i in face) for face in ((0,2,1),(0,3,2),(4,5,6),(4,6,7),
            (0,1,5),(0,5,4),(1,2,6),(1,6,5),(2,3,7),(2,7,6),(3,0,4),(3,4,7))]


def generate(path):
    import bpy
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    def cube(name, xyz, scale):
        bpy.ops.mesh.primitive_cube_add(size=1, location=xyz)
        ob = bpy.context.object; ob.name = name; ob.scale = scale
    # Non-identity translation and scale survive export/import; world-space
    # adjacency differs from the raw shared local unit cube vertices.
    cube('axle', (4, 2, 1), (2, .4, .4))
    cube('bearing_inner', (5.25, 2, 1), (.5, .4, .4))
    cube('bearing_outer', (2.75, 2, 1), (.5, .4, .4))
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB')


class Controls(unittest.TestCase):
    def test_contact_and_separation(self):
        a = box(0,1,0,1,0,1)
        self.assertTrue(geometry.multi_contact(a, box(1,2,0,1,0,1))['pass'])
        self.assertFalse(geometry.multi_contact(a, box(1.4,2.4,0,1,0,1))['pass'])

    def test_window_blocked(self):
        glass = box(-.5,.5,-.02,.02,1,2)
        wall = box(-2,-.6,-.1,.1,0,3) + box(.6,2,-.1,.1,0,3)
        self.assertTrue(geometry.aperture(glass, wall)['pass'])
        self.assertFalse(geometry.aperture(glass, wall + box(-.6,.6,-.1,.1,.8,2.2))['pass'])

    def test_missing_and_duplicate_fail_closed(self):
        result = geometry.audit({'axle': box(0,1,0,1,0,1), 'axle.001': box(0,1,0,1,0,1)})
        self.assertFalse(result['pass'])
        self.assertTrue(any(c['check'] == 'duplicate_label' for c in result['checks']))
        self.assertTrue(any(c['check'] == 'required_label' for c in result['checks']))

    def test_transformed_glb_round_trip(self):
        mixar = os.environ.get('MIXAR', 'C:/Program Files/Mixar/mixar.exe')
        if not os.path.isfile(mixar):
            self.skipTest('Mixar not found; set MIXAR to its executable')
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as d:
            glb, report = os.path.join(d,'control.glb'), os.path.join(d,'report.json')
            cmd = [mixar, '-b', '--factory-startup', '--threads', '4', '--python-exit-code', '5']
            built = subprocess.run(cmd+['--python',__file__,'--','generate',glb], capture_output=True, text=True)
            self.assertEqual(built.returncode, 0, built.stdout+'\n'+built.stderr)
            run = subprocess.run(cmd+['--python',os.path.join(HERE,'geometry.py'),'--',glb,report], capture_output=True, text=True)
            self.assertTrue(os.path.isfile(report), run.stdout+'\n'+run.stderr)
            with open(report, encoding='utf8') as f: result = json.load(f)
            contacts = [c for c in result['checks'] if c['check']=='axle_bearing_contact']
            self.assertEqual(len(contacts), 2)
            self.assertTrue(all(c['pass'] for c in contacts), str(contacts))
            self.assertFalse(result['pass'])  # Deliberately incomplete fixture.
            self.assertNotEqual(run.returncode, 0)


if __name__ == '__main__':
    if '--' in sys.argv and sys.argv[sys.argv.index('--')+1] == 'generate':
        generate(sys.argv[sys.argv.index('--')+2])
    else:
        unittest.main()
