"""Run with Python: python test_geometry.py; uses Mixar for GLB round trips.
Temporary GLBs and reports are written only under TMPDIR.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
MIXAR = 'C:/Program Files/Mixar/mixar.exe'
sys.path.insert(0, HERE)
import geometry


def generate(path, mutation):
    import bpy
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    def box(name, xyz, size, open_top=False):
        bpy.ops.mesh.primitive_cube_add(size=1, location=xyz)
        o = bpy.context.object; o.name = name; o.scale = size
        if open_top:
            import bmesh
            bm = bmesh.new(); bm.from_mesh(o.data)
            faces = [f for f in bm.faces if all(v.co.z > .49 for v in f.verts)]
            bmesh.ops.delete(bm, geom=faces, context='FACES'); bm.to_mesh(o.data); bm.free()
    box('floor',(0,1,-.1),(4,4,.2))
    for i in range(3):
        for side,x in [('left',-1),('right',1)]:
            box(f'shoe_{i}_{side}',(x,i,.1),(.4,.4,.2))
            lift = .35 if mutation == 'raised' and i == 1 and side == 'left' else 0
            box(f'jamb_{i}_{side}',(x,i,1.5+lift),(.4,.4,2.6), mutation == 'cap' and i == 1 and side == 'left')
        box(f'lintel_{i}',(0,i,2.95),(2.4,.4,.3))
    for side,x in [('left',-.7),('right',.7)]: box('brace_'+side,(x,0,2.65),(.2,.3,.3))
    box('rock_left',(-1.7,1,1.6),(.5,4,3.2))
    box('rock_right',(1.7,1,1.6),(.5,4,3.2))
    box('rock_ceiling',(0,1,3.45),(4,4,.5))
    box('rock_rear',(0,2.8,1.6),(4,.2,3.2))
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB')


class Tests(unittest.TestCase):
    def test_imported_glb_and_mutations(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as d:
            for mutation in ('good','raised','cap'):
                glb = os.path.join(d, mutation+'.glb'); report = os.path.join(d, mutation+'.json')
                cmd = [MIXAR,'-b','--factory-startup','--threads','4','--python-exit-code','5']
                built = subprocess.run(cmd+['--python',__file__,'--','generate',glb,mutation],capture_output=True,text=True)
                self.assertEqual(built.returncode, 0, built.stdout+'\n'+built.stderr)
                run = subprocess.run(cmd+['--python',os.path.join(HERE,'geometry.py'),'--',glb,report],capture_output=True,text=True)
                self.assertTrue(os.path.isfile(report), run.stdout+'\n'+run.stderr)
                with open(report, encoding='utf8') as f: r = json.load(f)
                failed = [c for c in r['checks'] if not c['pass']]
                print(mutation, 'exit',run.returncode,'failed',[(c['check'],c.get('label'),c.get('parts')) for c in failed], flush=True)
                if mutation == 'good':
                    self.assertEqual(run.returncode, 0, str(failed)); self.assertTrue(r['pass'])
                    self.assertEqual(sum(c['check']=='jamb_shoe' for c in r['checks']),6)
                    self.assertEqual(sum(c['check']=='lintel_jamb' for c in r['checks']),6)
                else:
                    self.assertNotEqual(run.returncode,0); self.assertFalse(r['pass'])
                    expected = 'jamb_shoe' if mutation == 'raised' else 'solid_topology'
                    self.assertTrue(any(c['check']==expected for c in failed), str(failed))

if __name__ == '__main__':
    if '--' in sys.argv and sys.argv[sys.argv.index('--')+1] == 'generate':
        args = sys.argv[sys.argv.index('--')+2:]; generate(*args)
    else: unittest.main()
