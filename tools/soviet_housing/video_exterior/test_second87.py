"""Missing secondleaf87 geometry/preservation tests; not mechanism certification."""
from pathlib import Path
import copy,hashlib,json,runpy,struct,sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-housing-video-exterior/review-65'
OUT=BASE/'second-leaf87'
RED='--baseline' in sys.argv
prior=runpy.run_path(str(Path(__file__).with_name('test_fidelity65.py')),run_name='second87_checks')
h=prior['h'];records=prior['records'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def binary(path):
    data=Path(path).read_bytes();n=struct.unpack_from('<I',data,12)[0];return data[28+n:]


class Second87(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.claim=json.loads((OUT/'claim.json').read_text());cls.items=[]
        for row in cls.claim['before86_models']:
            old=h.Audit(Path(row['path']));new=h.Audit(Path(row['path']) if RED else OUT/'candidate'/Path(row['path']).name)
            for obj in (old,new):
                result=obj.run()
                if result['errors']:raise AssertionError(result['errors'])
            cls.items.append((old,new))

    def test_second_leaf_present_recessed_right_leaf_unchanged(self):
        for old,new in self.items:
            roles=[]
            for mesh in new.doc['meshes']:
                for primitive in mesh['primitives']:
                    if new.doc['materials'][primitive['material']]['name']!='primary_entrance_brown_leaf':continue
                    ps=new.accessor(primitive['attributes']['POSITION'])[1];ix=np.asarray(new.accessor(primitive['indices'])[1]).reshape(-1,3)
                    roles.extend(tuple(ps[int(i)] for i in row) for row in ix)
            self.assertEqual(len(roles),56)
            meshes=[m for m in new.doc['meshes'] if m['name']=='primary_second_door_leaf87'];self.assertEqual(len(meshes),1)
            pr=meshes[0]['primitives'][0];points=np.asarray(new.accessor(pr['attributes']['POSITION'])[1]);ids=np.asarray(new.accessor(pr['indices'])[1]).reshape(-1,3)
            np.testing.assert_allclose(points.min(axis=0),(6.87,.75,3.985),rtol=0,atol=1e-6)
            np.testing.assert_allclose(points.max(axis=0),(7.45,2.71,4.035),rtol=0,atol=1e-6)
            self.assertEqual(len(ids),28)
            normals=np.asarray(new.accessor(pr['attributes']['NORMAL'])[1])
            for tri in ids:
                a,b,c=points[tri];n=np.cross(b-a,c-a);n/=np.linalg.norm(n);self.assertTrue(np.all(normals[tri]@n>.999))
            for x in (6.95,7.15,7.35):
                hits=h.ray((x,1.5,4.6),(0,0,-1),roles);self.assertTrue(hits);self.assertAlmostEqual(4.6-hits[0],4.035,places=5)
            self.assertAlmostEqual(4.6-h.ray((7.9,1.5,4.6),(0,0,-1),roles)[0],4.295,places=5)
            self.assertTrue(h.audit_tangent_basis(new)['passed']);self.assertEqual(new.stats['degenerate_triangles'],0)

    def test_all86corners_materials_images_nodes_preserved(self):
        for old,new in self.items:
            before,after=records(old),records(new);self.assertFalse(before-after)
            added=after-before;self.assertEqual(sum(added.values()),28);self.assertEqual({role for role,corners in added},{'primary_entrance_brown_leaf'})
            for role,corners in added:
                for corner in corners:
                    x,y,z=dict(corner)['POSITION'];self.assertTrue(6.86<x<7.46 and .74<y<2.72 and 3.98<z<4.04)
            self.assertEqual(binary(new.path)[:len(binary(old.path))],binary(old.path))
            self.assertEqual(new.doc['materials'],old.doc['materials']);self.assertEqual(new.doc['images'],old.doc['images'])
            self.assertEqual(new.doc['meshes'][:-1],old.doc['meshes']);self.assertEqual(new.doc['bufferViews'][:-5],old.doc['bufferViews']);self.assertEqual(new.doc['accessors'][:-5],old.doc['accessors'])
            for image in old.doc['images']:self.assertEqual(bytes(new.view(image['bufferView'])[0]),bytes(old.view(image['bufferView'])[0]))
            normalized=copy.deepcopy(new.doc);normalized['nodes']=normalized['nodes'][:-1];normalized['nodes'][0]['children']=normalized['nodes'][0]['children'][:-1];normalized['nodes'][0]['extras'].pop('second_leaf87')
            for key in ('meshes','bufferViews','accessors','buffers'):normalized[key]=copy.deepcopy(old.doc[key])
            self.assertEqual(normalized,old.doc)

    def test_previous_sources_choice_reference_top79_stop_canonical(self):
        c=self.claim
        for row in c['before86_models']:self.assertEqual(sha(row['path']),row['sha256'])
        for key in ('reference','top_approval','previous_delivery'):self.assertEqual(sha(c[key]),c[key+'_sha256'])
        previous=json.loads(Path(c['previous_delivery']).read_text())
        for path,digest in previous['sources'].items():self.assertEqual(sha(path),digest)
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),c['STOP_sha256'])
        canonical=json.loads((BASE.parent/'review-64/final-review-64.json').read_text())
        for row in canonical['records']:self.assertEqual(sha(row['model']),row['model_sha256'])
        for path,digest in canonical['protected_models'].items():self.assertEqual(sha(path),digest)


if __name__=='__main__':
    suite=unittest.TestSuite([Second87('test_second_leaf_present_recessed_right_leaf_unchanged')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(Second87)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
