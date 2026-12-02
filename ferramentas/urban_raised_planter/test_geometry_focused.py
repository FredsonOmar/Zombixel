"""Synthetic observer tests: these do not validate any exported model."""
import itertools, unittest
import numpy as np
import test_geometry as g

def box(bounds):
    lo,hi=bounds; tris=[]
    for axis,sign in itertools.product(range(3),(-1,1)):
        other=[i for i in range(3) if i!=axis];points=[]
        for u,v in ((0,0),(1,0),(1,1),(0,1)):
            p=lo.copy();p[axis]=(hi if sign>0 else lo)[axis];p[other[0]]=(hi if u else lo)[other[0]];p[other[1]]=(hi if v else lo)[other[1]];points.append(p)
        for inds in ((0,1,2),(0,2,3)):
            t=np.array([points[i] for i in inds]);n=np.cross(t[1]-t[0],t[2]-t[0])
            if n[axis]*sign<0:t=t[[0,2,1]]
            tris.append(t)
    return np.array(tris)
class Focused(unittest.TestCase):
    def test_nominal_and_controls(self):
        p={n:box(b) for n,b in g.B.items()};matched,_=g.match(p);r=g.verify(matched)
        self.assertEqual(len(r['interfaces']),12);self.assertEqual(len(r['pairs']),36)
        self.assertEqual(len(r['cavity_down_rays']),25);self.assertEqual(len(r['underside_up_rays']),9)
    def test_missing_and_changed_box(self):
        p={n:box(b) for n,b in g.B.items()}; del p['bottom']
        with self.assertRaises(AssertionError):g.match(p)
        p['bottom']=box(g.B['bottom'])*np.array([.9,1,1])
        with self.assertRaises(AssertionError):g.match(p)
    def test_bad_normals(self):
        class A:
            doc={'meshes':[{'primitives':[{'attributes':{'NORMAL':0}}]}]}
            def accessor(self,i):return None,[[0,2,0]]
        with self.assertRaises(AssertionError):g.raw_normal_lengths(A())
if __name__=='__main__':unittest.main()
