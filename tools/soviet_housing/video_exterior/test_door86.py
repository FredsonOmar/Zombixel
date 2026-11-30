"""Door86 exported geometry checks against independent static composition.
Reference selection, not real dimensions, kinematic or interior reconstruction.
"""
from pathlib import Path
from collections import Counter
import copy,hashlib,json,runpy,struct,sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-housing-video-exterior/review-65'
OUT=BASE/'door-photo86'
RED='--baseline' in sys.argv
prior=runpy.run_path(str(Path(__file__).with_name('test_fidelity65.py')),run_name='door86_audit_helpers')
h=prior['h'];records=prior['records'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def blob(path):
    data=Path(path).read_bytes();n=struct.unpack_from('<I',data,12)[0];return data[28+n:]


class Door86(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.claim=json.loads((OUT/'claim.json').read_text());cls.items=[]
        for row in cls.claim['before85_models']:
            old=h.Audit(Path(row['path']));new=h.Audit(Path(row['path']) if RED else OUT/'candidate'/Path(row['path']).name)
            for obj in (old,new):
                result=obj.run()
                if result['errors']:raise AssertionError(result['errors'])
            cls.items.append((old,new))

    def test_photo2_static_leaf_right_opening_left(self):
        for old,new in self.items:
            leaf=h.geometry(new,{'primary_entrance_brown_leaf'});self.assertEqual(len(leaf),28)
            points=np.asarray(leaf).reshape(-1,3)
            np.testing.assert_allclose(points.min(axis=0),(7.46,.75,4.245),atol=1e-6,rtol=0)
            np.testing.assert_allclose(points.max(axis=0),(8.18,2.71,4.295),atol=1e-6,rtol=0)
            for x,y in ((7.6,1.1),(7.9,1.8),(8.1,2.4)):
                hits=h.ray((x,y,4.6),(0,0,-1),leaf);self.assertTrue(hits);self.assertAlmostEqual(4.6-hits[0],4.295,places=5)
            for x in (6.95,7.15,7.35):self.assertFalse(h.ray((x,1.5,4.6),(0,0,-1),leaf))
            added=records(new)-records(old);pull=[]
            for (role,corners),count in added.items():
                if role=='galvanized_steel':pull.extend([dict(c)['POSITION'] for c in corners])
            self.assertTrue(pull);p=np.asarray(pull)
            np.testing.assert_allclose((p.min(axis=0)+p.max(axis=0))/2,(7.53,1.4,4.335),atol=1e-6,rtol=0)
            self.assertGreater(np.ptp(p[:,0]),np.ptp(p[:,1])*5)
            self.assertTrue(h.audit_tangent_basis(new)['passed']);self.assertEqual(new.stats['degenerate_triangles'],0)
            # Actual winding/normals agree on every transformed corner.
            for mesh in new.doc['meshes']:
                for primitive in mesh['primitives']:
                    role=new.doc['materials'][primitive['material']]['name']
                    if role not in ('primary_entrance_brown_leaf','galvanized_steel'):continue
                    xyz=np.asarray(new.accessor(primitive['attributes']['POSITION'])[1]);normals=np.asarray(new.accessor(primitive['attributes']['NORMAL'])[1]);ids=np.asarray(new.accessor(primitive['indices'])[1]).reshape(-1,3)
                    for tri in ids:
                        p=xyz[tri]
                        if not ((p[:,0]>7.4)&(p[:,0]<8.3)&(p[:,1]>.7)&(p[:,1]<2.8)&(p[:,2]>4.2)&(p[:,2]<4.4)).all():continue
                        n=np.cross(p[1]-p[0],p[2]-p[0]);n/=np.linalg.norm(n)
                        self.assertTrue(np.all(normals[tri]@n>.999))

    def test_only_leaf_pull_kick_records_change(self):
        for old,new in self.items:
            before,after=records(old),records(new);removed,added=before-after,after-before
            self.assertEqual(sum(removed.values()),84);self.assertEqual(sum(added.values()),56)
            rolecounts=lambda delta:Counter({role:sum(count for (r,c),count in delta.items() if r==role) for role in {r for r,c in delta}})
            self.assertEqual(rolecounts(removed),{'primary_entrance_brown_leaf':28,'galvanized_steel':56})
            self.assertEqual(rolecounts(added),{'primary_entrance_brown_leaf':28,'galvanized_steel':28})
            for role,corners in removed:
                for corner in corners:
                    x,y,z=dict(corner)['POSITION'];self.assertTrue(6.74<x<7.02 and .74<y<2.72 and 4.19<z<5.54)
            for role,corners in added:
                for corner in corners:
                    x,y,z=dict(corner)['POSITION'];self.assertTrue(7.44<x<8.19 and .74<y<2.72 and 4.24<z<4.38)
            self.assertEqual(blob(new.path)[:len(blob(old.path))],blob(old.path))
            self.assertEqual(new.doc['materials'],old.doc['materials']);self.assertEqual(new.doc['images'],old.doc['images'])
            for i,image in enumerate(old.doc['images']):self.assertEqual(bytes(new.view(new.doc['images'][i]['bufferView'])[0]),bytes(old.view(image['bufferView'])[0]))
            norm=copy.deepcopy(new.doc);norm['nodes'][0]['extras'].pop('door_pose86_override')
            for key in ('meshes','buffers','accessors','bufferViews'):norm[key]=copy.deepcopy(old.doc[key])
            self.assertEqual(norm,old.doc)

    def test_sources_85_top79_stop_canonical_preserved(self):
        for row in self.claim['before85_models']:self.assertEqual(sha(row['path']),row['sha256'])
        for key in ('previous_delivery','top_approval','reference'):self.assertEqual(sha(self.claim[key]),self.claim[key+'_sha256'])
        d=json.loads(Path(self.claim['previous_delivery']).read_text())
        for p,digest in d['sources'].items():self.assertEqual(sha(p),digest)
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),self.claim['STOP_sha256'])
        canonical=json.loads((BASE.parent/'review-64/final-review-64.json').read_text())
        for row in canonical['records']:self.assertEqual(sha(row['model']),row['model_sha256'])
        for p,digest in canonical['protected_models'].items():self.assertEqual(sha(p),digest)


if __name__=='__main__':
    suite=unittest.TestSuite([Door86('test_photo2_static_leaf_right_opening_left')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(Door86)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
