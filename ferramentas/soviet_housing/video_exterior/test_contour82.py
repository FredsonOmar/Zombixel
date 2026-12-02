"""Independent exported bulb82 bounds/curvature and exact81 preservation.
Finite silhouette samples, not physical lamp identity or full fidelity proof.
"""
from pathlib import Path
from collections import Counter
import copy,hashlib,json,math,runpy,struct,sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-housing-video-exterior/review-65'
OUT=BASE/'bulb-contour82'
RED='--baseline' in sys.argv
prior=runpy.run_path(str(Path(__file__).with_name('test_fidelity65.py')),run_name='contour82_audit_helpers')
h=prior['h'];records=prior['records'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def blob(path):
    data=Path(path).read_bytes();n=struct.unpack_from('<I',data,12)[0];return data[28+n:]


class Contour82(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.claim=json.loads((OUT/'claim.json').read_text());cls.items=[]
        for row in cls.claim['before81_models']:
            old=h.Audit(Path(row['path']));new=h.Audit(Path(row['path']) if RED else OUT/'candidate-refined'/Path(row['path']).name)
            for obj in (old,new):
                result=obj.run()
                if result['errors']:raise AssertionError(result['errors'])
            cls.items.append((old,new))

    def test_rounder_bulb_same_envelope_and_clearance(self):
        m=3.02+.27*(4.84-4.05)/2.01-.0005
        for old,new in self.items:
            a=h.geometry(old,{'primary_lamp81_bulb'});b=h.geometry(new,{'primary_lamp81_bulb'})
            self.assertEqual(len(a),448);self.assertEqual(len(b),1920)
            p=np.asarray(b).reshape(-1,3)
            self.assertAlmostEqual(float(p[:,1].min()),m-.218,places=5)
            self.assertAlmostEqual(float(p[:,1].max()),m-.068,places=5)
            self.assertAlmostEqual(float(p[:,0].max()-p[:,0].min()),.112,places=5)
            self.assertAlmostEqual(float(p[:,2].max()-p[:,2].min()),.112,places=5)
            self.assertGreater(float(p[:,1].min()),2.89)
            before_errors=[];after_errors=[]
            for depth in (.160,.180,.195,.207,.216):
                desired=.056*math.sqrt(1-((depth-.148)/.070)**2)
                oldhit=h.ray((7.70,m-depth,4.84),(-1,0,0),a)[0]
                newhit=h.ray((7.70,m-depth,4.84),(-1,0,0),b)[0]
                before_errors.append(abs(.20-oldhit-desired));after_errors.append(abs(.20-newhit-desired))
            self.assertLess(max(after_errors),.00025)
            self.assertLess(sum(after_errors),sum(before_errors)*.5)
            self.assertTrue(h.audit_tangent_basis(new)['passed'])
            self.assertEqual(new.stats['degenerate_triangles'],0)

    def test_only_bulb_geometry_all_other_resources_exact(self):
        for old,new in self.items:
            before,after=records(old),records(new)
            for delta in (before-after,after-before):
                self.assertEqual({role for role,corners in delta},{'primary_lamp81_bulb'})
                for role,corners in delta:
                    for corner in corners:
                        x,y,z=dict(corner)['POSITION'];self.assertTrue(7.443<x<7.557 and 2.90<y<3.06 and 4.783<z<4.897)
            self.assertEqual(blob(new.path)[:len(blob(old.path))],blob(old.path))
            self.assertEqual(new.doc['materials'],old.doc['materials']);self.assertEqual(new.doc['nodes'],old.doc['nodes']);self.assertEqual(new.doc['images'],old.doc['images'])
            self.assertEqual(len(new.doc['images']),34)
            for i in range(34):self.assertEqual(bytes(new.view(new.doc['images'][i]['bufferView'])[0]),bytes(old.view(old.doc['images'][i]['bufferView'])[0]))
            normalized=copy.deepcopy(new.doc)
            self.assertEqual(len(new.doc['bufferViews']),len(old.doc['bufferViews'])+5)
            self.assertEqual(len(new.doc['accessors']),len(old.doc['accessors'])+5)
            self.assertEqual(new.doc['bufferViews'][:-5],old.doc['bufferViews']);self.assertEqual(new.doc['accessors'][:-5],old.doc['accessors'])
            for i,(a,b) in enumerate(zip(old.doc['meshes'],new.doc['meshes'])):
                if a['name']=='primary_lamp81_bulb':normalized['meshes'][i]=copy.deepcopy(a)
                else:self.assertEqual(a,b)
            for key in ('accessors','bufferViews','buffers'):normalized[key]=copy.deepcopy(old.doc[key])
            self.assertEqual(normalized,old.doc)

    def test_sources_baseline_acceptance_canonical_stop(self):
        for row in self.claim['before81_models']:self.assertEqual(sha(row['path']),row['sha256'])
        self.assertEqual(sha(self.claim['previous_delivery']),self.claim['previous_delivery_sha256'])
        previous=json.loads(Path(self.claim['previous_delivery']).read_text())
        for path,digest in previous['sources'].items():self.assertEqual(sha(path),digest)
        self.assertEqual(sha(self.claim['top_approval']),self.claim['top_approval_sha256'])
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),self.claim['STOP_sha256'])
        canonical=json.loads((BASE.parent/'review-64/final-review-64.json').read_text())
        for row in canonical['records']:self.assertEqual(sha(row['model']),row['model_sha256'])
        for path,digest in canonical['protected_models'].items():self.assertEqual(sha(path),digest)


if __name__=='__main__':
    suite=unittest.TestSuite([Contour82('test_rounder_bulb_same_envelope_and_clearance')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(Contour82)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
