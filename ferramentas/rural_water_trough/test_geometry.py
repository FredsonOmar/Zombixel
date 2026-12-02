"""Controls mutate real exported triangles in memory, never the GLB."""
import copy
import unittest
from pathlib import Path
import numpy as np
import check_geometry as audit

MODEL=Path(__file__).resolve().parents[2]/'output/rural-water-trough/staging/final-b.glb'

class GeometryControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.nodes=audit.g.collect(MODEL)
    def changed(self): return [(n,f.copy()) for n,f in self.nodes]
    def require_red(self,nodes,key):
        result=audit.inspect(nodes)
        self.assertFalse(result['passed'])
        self.assertFalse(result['checks'][key],key)
    def test_real(self): self.assertTrue(audit.inspect(self.nodes)['passed'])
    def test_lift_all(self):
        nodes=[(n,f+np.array([0,0,.02])) for n,f in self.changed()]
        self.require_red(nodes,'ground_datum_l')
    def test_removed_feet(self):
        for name in ('transverse_sleeper_l','transverse_sleeper_r'):
            self.require_red([(n,f) for n,f in self.changed() if n!=name],'exact_three_named_meshes')
    def test_moved_feet(self):
        for label in ('l','r'):
            for delta,key in (([0,0,.02],'ground_datum_'+label),([0,0,-.02],'ground_datum_'+label),([0,1,0],'footprint_covered_'+label)):
                nodes=[(n,f+delta if n=='transverse_sleeper_'+label else f) for n,f in self.changed()]
                self.require_red(nodes,key)
    def test_removed_ground_triangle(self):
        for label in ('l','r'):
            nodes=self.changed();name='transverse_sleeper_'+label
            for i,(n,f) in enumerate(nodes):
                if n==name:
                    normals,_=audit.normals(f);idx=np.flatnonzero(normals[:,2]<-1e-10)[0]
                    nodes[i]=(n,np.delete(f,idx,axis=0))
            self.require_red(nodes,'closed_oriented_shell_'+name)
    def test_removed_floor(self):
        nodes=self.changed();n,f=nodes[0]
        normal,_=audit.normals(f)
        floor=(normal[:,2]>1e-10)&(np.max(abs(f[:,:,2]-.27),axis=1)<audit.EPS)
        self.assertGreater(int(floor.sum()),0)
        nodes[0]=(n,f[~floor]);self.require_red(nodes,'open_cavity_center')
    def test_cap(self):
        nodes=self.changed();n,f=nodes[0]
        cap=np.array([[[-1.05,-.3,.65],[1.05,-.3,.65],[1.05,.3,.65]],[[-1.05,-.3,.65],[1.05,.3,.65],[-1.05,.3,.65]]])
        nodes[0]=(n,np.concatenate((f,cap)));self.require_red(nodes,'open_cavity_center')
    def test_remove_wall_faces(self):
        nodes=self.changed();n,f=nodes[0]
        normal,_=audit.normals(f)
        wall=(np.abs(normal[:,1])>1e-8)&(np.min(f[:,:,0],axis=1)<0)&(np.max(f[:,:,0],axis=1)>0)
        self.assertGreater(int(wall.sum()),0)
        nodes[0]=(n,f[~wall]);self.require_red(nodes,'both_side_wall_hits')
    def test_plug_between_walls(self):
        nodes=self.changed();n,f=nodes[0]
        plug=np.array([[[-.1,0,.3],[.1,0,.3],[.1,0,.6]],[[-.1,0,.3],[.1,0,.6],[-.1,0,.6]]])
        nodes[0]=(n,np.concatenate((f,plug)));self.require_red(nodes,'wall_to_wall_clear_at_center')
    def test_duplicate_surface(self):
        foot=dict(self.nodes)['transverse_sleeper_l']
        same,opposed=audit.coplanar(foot,foot.copy())
        self.assertGreater(same,1e-8)

    def test_nominal_support_and_distributed_cavity_contract(self):
        result=audit.inspect(self.nodes)
        for key in ('nominal_sleeper_l','nominal_sleeper_r','distributed_floor_and_underside','distributed_rim'):
            self.assertIn(key,result['checks'])
            self.assertTrue(result['checks'][key])
        self.assertGreaterEqual(len(result['details']['cavity_samples']),45)

    def test_narrowed_support_does_not_shrink_required_target(self):
        nodes=[(n,f*np.array([1,.5,1]) if n=='transverse_sleeper_l' else f) for n,f in self.changed()]
        self.require_red(nodes,'nominal_sleeper_l')

    def test_basin_separation_and_penetration_rejected(self):
        for dz in (.002,-.002):
            nodes=[(n,f+np.array([0,0,dz]) if n=='continuous_basin' else f) for n,f in self.changed()]
            self.require_red(nodes,'interface_plane_l')

    def test_removed_required_basin_support_triangle(self):
        nodes=self.changed();n,f=nodes[0]
        normal,_=audit.normals(f)
        for index in np.flatnonzero((normal[:,2]<-1e-10)&(np.max(abs(f[:,:,2]-.14),axis=1)<audit.EPS)):
            candidate=[(n,np.delete(f,index,axis=0))]+nodes[1:]
            result=audit.inspect(candidate)
            if not result['checks']['footprint_covered_l']:
                self.assertFalse(result['passed'])
                return
        self.fail('Removing a real underside triangle must expose required left footprint')

if __name__=='__main__':unittest.main(verbosity=2)
