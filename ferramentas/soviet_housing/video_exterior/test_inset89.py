"""Inset89: independent surface/ray tests and exact outside-front preservation."""
from pathlib import Path
import copy,hashlib,json,runpy,struct,sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-housing-video-exterior/review-65'
OUT=BASE/'door-inset89'
RED='--baseline' in sys.argv
prior=runpy.run_path(str(Path(__file__).with_name('test_fidelity65.py')),run_name='inset89_checks')
h=prior['h'];records=prior['records'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def binary(path):
    data=Path(path).read_bytes();n=struct.unpack_from('<I',data,12)[0];return data[28+n:]


def face_triangles(obj):
    meshes=[m for m in obj.doc['meshes'] if m['name']=='primary_right_leaf_inset89']
    if not meshes:return []
    assert len(meshes)==1 and len(meshes[0]['primitives'])==1
    pr=meshes[0]['primitives'][0];ps=np.asarray(obj.accessor(pr['attributes']['POSITION'])[1]);ix=np.asarray(obj.accessor(pr['indices'])[1]).reshape(-1,3)
    return ps[ix]


class Inset89(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.claim=json.loads((OUT/'claim.json').read_text());cls.items=[]
        for row in cls.claim['before88_models']:
            old=h.Audit(Path(row['path']));new=h.Audit(Path(row['path']) if RED else OUT/'candidate'/Path(row['path']).name)
            for obj in (old,new):
                result=obj.run()
                if result['errors']:raise AssertionError(result['errors'])
            cls.items.append((old,new))

    def test_shallow_inset_real_surface_rays_and_projected_coverage(self):
        for old,new in self.items:
            tri=face_triangles(new);self.assertEqual(len(tri),18)
            cross=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);self.assertTrue((cross[:,2]>0).all())
            self.assertAlmostEqual(float(cross[:,2].sum()/2),(float(np.float32(8.178900718688965))-float(np.float32(7.461099147796631)))*(float(np.float32(2.7079999446868896))-float(np.float32(.7519999742507935))),places=6)
            # Independent nominal samples: retained rim, bevel interpolation, inset centre.
            samples=[(7.475,1.8,4.294999599456787),(8.165,1.8,4.294999599456787),(7.8,2.69,4.294999599456787),(7.8,.77,4.294999599456787),(7.8,1.8,4.29),(7.6,2.5,4.29),(7.4935,1.8,(4.294999599456787+4.29)/2),(8.1465,1.8,(4.294999599456787+4.29)/2)]
            for x,y,z in samples:
                hits=h.ray((x,y,4.6),(0,0,-1),tri);self.assertTrue(hits);self.assertAlmostEqual(4.6-hits[0],z,delta=1e-6)
            self.assertEqual(new.stats['degenerate_triangles'],0);self.assertTrue(h.audit_tangent_basis(new)['passed'])

    def test_exact88_outside2front_triangles_resources_and_document(self):
        for old,new in self.items:
            before,after=records(old),records(new);removed,added=before-after,after-before
            self.assertEqual(sum(removed.values()),2);self.assertEqual(sum(added.values()),18)
            self.assertEqual({role for role,corners in removed},{'primary_entrance_brown_leaf'});self.assertEqual({role for role,corners in added},{'primary_entrance_brown_leaf'})
            for role,corners in removed:
                self.assertTrue(all(abs(dict(c)['POSITION'][2]-4.295)<1e-6 for c in corners))
            for role,corners in added:
                for c in corners:
                    x,y,z=dict(c)['POSITION'];self.assertTrue(7.46109<x<8.17891 and .75199<y<2.70801 and 4.28999<z<4.29501)
            self.assertEqual(after-added,before-removed)
            self.assertEqual(new.doc['materials'],old.doc['materials']);self.assertEqual(new.doc['images'],old.doc['images'])
            self.assertEqual(binary(new.path)[:len(binary(old.path))],binary(old.path))
            for image in old.doc['images']:self.assertEqual(bytes(new.view(image['bufferView'])[0]),bytes(old.view(image['bufferView'])[0]))
            normalized=copy.deepcopy(new.doc);normalized['nodes']=normalized['nodes'][:-1];normalized['nodes'][0]['children']=normalized['nodes'][0]['children'][:-1];normalized['nodes'][0]['extras'].pop('door_inset89')
            for key in ('meshes','bufferViews','accessors','buffers'):normalized[key]=copy.deepcopy(old.doc[key])
            self.assertEqual(normalized,old.doc)

    def test_previous_choice_top79_STOP_canonical14_preserved(self):
        c=self.claim
        for row in c['before88_models']:self.assertEqual(sha(row['path']),row['sha256'])
        for key in ('reference','top_approval','previous_delivery'):self.assertEqual(sha(c[key]),c[key+'_sha256'])
        previous=json.loads(Path(c['previous_delivery']).read_text())
        for path,digest in previous['sources'].items():self.assertEqual(sha(path),digest)
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),c['STOP_sha256'])
        canonical=json.loads((BASE.parent/'review-64/final-review-64.json').read_text())
        for row in canonical['records']:self.assertEqual(sha(row['model']),row['model_sha256'])
        self.assertEqual(len(canonical['protected_models']),14)
        for path,digest in canonical['protected_models'].items():self.assertEqual(sha(path),digest)


if __name__=='__main__':
    suite=unittest.TestSuite([Inset89('test_shallow_inset_real_surface_rays_and_projected_coverage')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(Inset89)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
