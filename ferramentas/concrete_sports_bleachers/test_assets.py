"""Offline checks and negative controls; no engine or output files."""
import importlib.util
from pathlib import Path
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('bleacher_validate', ROOT/'ferramentas/concrete_sports_bleachers/validate.py')
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)


def box(x0,x1,d0,d1,y0,y1):
    # glTF coordinates: horizontal X/Z and vertical Y; depth = -Z.
    p=np.array([[x,y,-d] for y in (y0,y1) for d in (d0,d1) for x in (x0,x1)],dtype=float)
    faces=((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3))
    return np.array([[p[a],p[b],p[c]] for a,b,c,d in faces for a,b,c in ((a,b,c),(a,c,d))])


def fixture():
    groups={}
    for r in range(5):
        for side,(x0,x1) in (('Left',(-5.,-.7)),('Right',(.7,5.))):
            top=.5+r*.4; d=r*.8
            groups[f'Seat row {r+1} {side}']=box(x0,x1,d,d+.8,top-.1,top)
            groups[f'Support row {r+1} {side}']=box(x0+.2,x1-.2,d+.1,d+.7,0,top-.1)
    for s in range(10):
        groups[f'Aisle step {s+1}']=box(-.7,.7,s*.4,(s+1)*.4,0,.3+s*.2)
    return groups


class Tests(unittest.TestCase):
    def test_grid_and_negative_controls(self):
        g=fixture(); v.audit_grid(g)
        bad=dict(g); bad['obstruction']=box(-.6,.6,1.65,1.95,2.,2.2)
        with self.assertRaises(ValueError): v.audit_grid(bad)
        bad=dict(g); del bad['Aisle step 5']
        with self.assertRaises(ValueError): v.audit_grid(bad)
        bad=dict(g); bad['Aisle step 5']=g['Aisle step 5']+np.array([0,.1,0])
        with self.assertRaises(ValueError): v.audit_grid(bad)
        bad=dict(g); bad['Support row 3 Left']=g['Support row 3 Left'].copy(); bad['Support row 3 Left'][:,:,1]*=.5
        with self.assertRaises(ValueError): v.audit_grid(bad)
        # Preserve the correct box bounds but remove its top triangles: an AABB-only
        # checker would accept this hole, while actual ray samples reject it.
        bad=dict(g); seat=g['Seat row 1 Left']; bad['Seat row 1 Left']=seat[2:]
        # Instead explicitly remove both triangles lying on the top plane.
        bad['Seat row 1 Left']=seat[~np.all(np.isclose(seat[:,:,1],.5),axis=1)]
        with self.assertRaises(ValueError): v.audit_grid(bad)

    def test_tangent_negative_controls(self):
        p=np.array([[0.,0,0],[1,0,0],[0,1,0]]); n=np.tile([0.,0,1],(3,1)); uv=np.array([[0.,0],[1,0],[0,1]]); ix=np.array([[0,1,2]])
        t=np.tile([1.,0,0,1],(3,1))
        self.assertEqual(v.base.tangent_stats(p,n,t,uv,ix)['wrong_handedness'],0)
        t[:,3]=-1
        self.assertGreater(v.base.tangent_stats(p,n,t,uv,ix)['wrong_handedness'],0)
        self.assertGreater(v.base.tangent_stats(p,n,t,np.zeros((3,2)),ix)['uv_degenerate_triangles'],0)

    def test_reject_missing_provenance(self):
        with self.assertRaises((FileNotFoundError, ValueError)):
            v.check_provenance(ROOT/'nonexistent-provenance-control.json')

    @unittest.skipUnless(v.DEFAULT.exists() and v.MANIFEST.exists(), 'candidate GLB and provenance not yet available')
    def test_actual_candidate(self):
        result=v.check()
        self.assertEqual(result['status'],'pass')
        self.assertGreater(result['triangles'],0)
        self.assertGreater(result['tangent_corners'],0)
        self.assertTrue(result['sources'])


if __name__=='__main__': unittest.main()
