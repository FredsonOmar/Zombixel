"""Acceptance of volumetric loose fibers; all mutations stay in memory."""
from pathlib import Path
import importlib.util,json,os,unittest
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
INPUT=Path(os.environ.get('FIBER_R03_INPUT',str(ROOT/'output/harvested-fiber-tuft/refinement-03b/staging/frame-fixed-a.glb')))
class Geometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path=HERE/'check_geometry.py';cls.q=None
        if path.exists():
            s=importlib.util.spec_from_file_location('fiber03_test_checker',path);cls.q=importlib.util.module_from_spec(s);s.loader.exec_module(cls.q)
            cls.spec=json.loads((HERE/'nominal.json').read_text(encoding='utf8'));cls.nodes,_=cls.q.read_scene(INPUT);cls.part=cls.spec['parts'][0];cls.prim=dict(cls.nodes)[cls.part['name']];cls.f=cls.prim[0][1]
    def test_actual_volumetric_contract(self):
        self.assertIsNotNone(self.q,'Revision03 independent geometry observer not implemented')
        r=self.q.inspect(self.nodes,self.spec);self.assertTrue(r['passed'],r['errors']);self.assertEqual(len(r['separation_pairs']),2016);self.assertGreater(r['dimensions_artist_m'][2],.006)
    def changed_shape(self,f):return self.q.shape(self.part,[(self.prim[0][0],f)],self.spec['materials'])
    def test_missing_strand(self):self.assertFalse(self.q.inspect(self.nodes[1:],self.spec)['passed'])
    def test_moved_vertex(self):
        f=self.f.copy();f[0,0,1]+=.0001;self.assertFalse(self.changed_shape(f)['passed'])
    def test_removed_and_duplicated_triangle(self):
        self.assertFalse(self.changed_shape(self.f[1:])['passed']);self.assertFalse(self.changed_shape(np.concatenate([self.f,self.f[:1]]))['passed'])
    def test_reversed_triangle(self):
        f=self.f.copy();f[0]=f[0,::-1];self.assertFalse(self.changed_shape(f)['passed'])
    def test_missing_each_cap(self):
        for k in (0,24):
            x=self.part['sections'][k]['center'][0];mask=np.all(abs(self.f[:,:,0]-x)<self.q.TOL,axis=1);self.assertEqual(int(mask.sum()),6);self.assertFalse(self.changed_shape(self.f[~mask])['passed'])
    def test_global_raised_and_buried(self):
        for dz in (.0002,-.0002):
            nodes=[(name,[(mat,f+[0,0,dz]) for mat,f in prim]) for name,prim in self.nodes];self.assertFalse(self.q.inspect(nodes,self.spec)['passed'])
    def test_flattened_old_style_rejected(self):
        nodes=[]
        for name,prim in self.nodes:
            changed=[]
            for mat,f in prim:
                f=f.copy();f[:,:,2]*=.01;changed.append((mat,f))
            nodes.append((name,changed))
        self.assertFalse(self.q.inspect(nodes,self.spec)['passed'])
    def test_material_swap(self):self.assertFalse(self.q.shape(self.part,[(self.spec['materials'][1]['name'],self.f)],self.spec['materials'])['passed'])
    def test_overlap_rejected(self):
        import copy
        parts=copy.deepcopy(self.spec['parts'][:2]);parts[1]['sections']=copy.deepcopy(parts[0]['sections']);self.assertFalse(self.q.separation(parts)[0]['passed'])
    def test_old_study02_rejected(self):
        nodes,_=self.q.read_scene(ROOT/'assets/environment_3d/harvested_fiber_tuft/revision_02/fibras_colhidas.glb');self.assertFalse(self.q.inspect(nodes,self.spec)['passed'])
if __name__=='__main__':unittest.main(verbosity=2)
