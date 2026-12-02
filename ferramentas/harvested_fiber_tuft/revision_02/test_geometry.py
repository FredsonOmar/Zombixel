"""Negative controls on the actual raw GLB; mutations remain in memory."""
import copy, hashlib, json, sys, unittest
from pathlib import Path
import numpy as np
import check_geometry as q

ROOT=q.ROOT
GLB=ROOT/'output/harvested-fiber-tuft/refinement-02/staging/raw-a.glb'
REPORT=ROOT/'output/harvested-fiber-tuft/refinement-02/geometry-qa/negative-controls.json'

class Controls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec=json.loads((q.HERE/'nominal.json').read_text(encoding='utf8'))
        cls.nodes,cls.tangent=q.read_scene(GLB); cls.by=dict(cls.nodes)
        cls.part=cls.spec['parts'][0]; cls.mat=cls.spec['materials'];cls.prim=cls.by[cls.part['name']]
        cls.faces=cls.prim[0][1]
    def result(self,faces): return q.shape(self.part,[(self.prim[0][0],faces)],self.mat)
    def test_baseline(self):
        r=q.inspect(self.nodes,self.spec);self.assertTrue(r['passed'],r['errors']);self.assertEqual(len(r['separation_pairs']),2016)
    def test_missing_strand(self): self.assertFalse(q.inspect(self.nodes[1:],self.spec)['passed'])
    def test_moved_vertex(self):
        f=self.faces.copy();f[0,0,1]+=0.00001;self.assertFalse(self.result(f)['passed'])
    def test_removed_triangle(self): self.assertFalse(self.result(self.faces[1:])['passed'])
    def test_duplicate_triangle(self): self.assertFalse(self.result(np.concatenate([self.faces,self.faces[:1]]))['passed'])
    def test_reversed_triangle(self):
        f=self.faces.copy();f[0]=f[0,::-1];self.assertFalse(self.result(f)['passed'])
    def test_raised(self): self.assertIn('datum',self.result(self.faces+[0,0,.0002])['errors'])
    def test_buried(self): self.assertIn('datum',self.result(self.faces-[0,0,.0002])['errors'])
    def test_missing_caps(self):
        for section in (0,24):
            v,_=q.nominal(self.part);x=v[8*section,0]; mask=np.all(abs(self.faces[:,:,0]-x)<q.TOL,axis=1)
            self.assertEqual(int(mask.sum()),6);r=self.result(self.faces[~mask]);self.assertFalse(r['passed']);self.assertGreater(r['bad_oriented_edges'],0)
    def test_material_swap(self): self.assertFalse(q.shape(self.part,[(self.mat[1]['name'],self.faces)],self.mat)['passed'])
    def test_inter_strand_overlap(self):
        parts=copy.deepcopy(self.spec['parts'][:2]);a,b=parts
        # Exact nominal overlap creates a genuinely overlapping closed solid.
        b['sections']=copy.deepcopy(a['sections']);pair=q.separation(parts)[0]
        self.assertFalse(pair['passed']);self.assertLess(pair['conservative_gap_m'],0)
        moved=self.faces.copy();self.assertFalse(q.shape(self.spec['parts'][1],[(self.mat[1]['name'],moved)],self.mat)['passed'])
    def test_nominal_tolerance_margin(self):
        r=q.inspect(self.nodes,self.spec);gap=min(x['conservative_gap_m'] for x in r['separation_pairs'] if x['conservative_gap_m'] is not None)
        tip=min(s['radius_z'] for p in self.spec['parts'] for s in (p['sections'][0],p['sections'][-1]));self.assertGreater(gap,100*q.TOL);self.assertGreater(tip,100*q.TOL)

if __name__=='__main__':
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Controls);result=unittest.TextTestRunner(verbosity=2).run(suite)
    record={'passed':result.wasSuccessful(),'tests_run':result.testsRun,'failures':[(str(a),b) for a,b in result.failures],'errors':[(str(a),b) for a,b in result.errors],'skipped':[(str(a),b) for a,b in result.skipped],'sha256':hashlib.sha256(GLB.read_bytes()).hexdigest()}
    REPORT.write_text(json.dumps(record,indent=2,allow_nan=False)+'\n',encoding='utf8');print(json.dumps(record));sys.exit(0 if result.wasSuccessful() and not result.skipped else 1)
