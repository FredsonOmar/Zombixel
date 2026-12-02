"""Independent92 nominal closure/coverage and exact91 preservation; no operability claim."""
from pathlib import Path
from collections import Counter
import copy,hashlib,json,runpy,struct,sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'output/soviet-housing-video-exterior/review-65';OUT=BASE/'door-seals92'
RED='--baseline' in sys.argv
prior=runpy.run_path(str(Path(__file__).with_name('test_fidelity65.py')),run_name='seals92_checks');h=prior['h'];records=prior['records'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
NOMINAL={'left_stop':((6.816,.728,4.245),(6.856,2.726,4.288)),'right_stop':((8.144,.728,4.245),(8.184,2.726,4.288)),'top_stop':((6.816,2.704,4.245),(8.184,2.73,4.288)),'bottom_stop':((6.724,.718,4.245),(8.276,.75,4.501)),'centre_stop':((7.486,.752,4.245),(7.514,2.706,4.284)),'left_corner_cap':((6.724,2.738,4.285),(6.777,2.796,4.501)),'right_corner_cap':((8.223,2.738,4.285),(8.276,2.796,4.501))}


def triangles(obj,name):
    mesh=next((m for m in obj.doc['meshes'] if m['name']=='primary_door92_'+name),None)
    if mesh is None:return np.empty((0,3,3)),None
    assert len(mesh['primitives'])==1;p=mesh['primitives'][0];ps=np.asarray(obj.accessor(p['attributes']['POSITION'])[1]);ix=np.asarray(obj.accessor(p['indices'])[1]).reshape(-1,3);return ps[ix],p


def binary(path):
    data=Path(path).read_bytes();n=struct.unpack_from('<I',data,12)[0];return data[28+n:]


class Seals92(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=json.loads((OUT/'claim.json').read_text());cls.items=[]
        for row in cls.c['before91_models']:
            old=h.Audit(Path(row['path']));new=h.Audit(Path(row['path']) if RED else OUT/'candidate'/Path(row['path']).name)
            for obj in (old,new):
                result=obj.run()
                if result['errors']:raise AssertionError(result['errors'])
            cls.items.append((old,new))

    def test_nominal7solids_block_gaps_with_normals_and_real_front_coverage(self):
        for old,new in self.items:
            self.assertEqual({m['name'] for m in new.doc['meshes'] if m['name'].startswith('primary_door92_')},{'primary_door92_'+k for k in NOMINAL})
            alltri=[]
            for name,(lo,hi) in NOMINAL.items():
                tri,pr=triangles(new,name);self.assertEqual(len(tri),12);np.testing.assert_array_equal(tri.min(axis=(0,1)),np.asarray(lo,dtype=np.float32));np.testing.assert_array_equal(tri.max(axis=(0,1)),np.asarray(hi,dtype=np.float32));alltri.extend(tri)
                self.assertEqual(new.doc['materials'][pr['material']]['name'],'primary_entrance_brown_leaf');center=(np.asarray(lo)+np.asarray(hi))/2
                ns=np.asarray(new.accessor(pr['attributes']['NORMAL'])[1]);ix=np.asarray(new.accessor(pr['indices'])[1]).reshape(-1,3)
                for ids,t in zip(ix,tri):
                    n=np.cross(t[1]-t[0],t[2]-t[0]);n/=np.linalg.norm(n);self.assertGreater(float(n@(t.mean(axis=0)-center)),0);self.assertTrue((ns[ids]@n>.999).all())
                for u in (.15,.5,.85):
                    for v in (.15,.5,.85):
                        x=lo[0]+u*(hi[0]-lo[0]);y=lo[1]+v*(hi[1]-lo[1]);hits=h.ray((x,y,4.7),(0,0,-1),tri);self.assertTrue(hits);self.assertAlmostEqual(4.7-hits[0],hi[2],delta=1e-6)
            # Gap-centre queries, not door-centre hits that would pass without closures.
            for x,y,z in [(6.837,1.5,4.288),(8.163,1.5,4.288),(7.5,1.5,4.284),(7.1,.74,4.501),(7.9,.74,4.501),(7.1,2.715,4.288),(7.9,2.715,4.288),(6.75,2.765,4.501),(8.25,2.765,4.501)]:
                hits=h.ray((x,y,4.7),(0,0,-1),alltri);self.assertTrue(hits);self.assertAlmostEqual(4.7-hits[0],z,delta=1e-6)
            for x in (6.735,6.79,8.21,8.265):
                hits=h.ray((x,.735,4.7),(0,0,-1),alltri);self.assertTrue(hits);self.assertAlmostEqual(4.7-hits[0],4.501,delta=1e-6)
            self.assertTrue(h.audit_tangent_basis(new)['passed']);self.assertEqual(new.stats['degenerate_triangles'],0)

    def test_all91corners_meshes_materials_images_and_handles_exact(self):
        for old,new in self.items:
            before,after=records(old),records(new);self.assertFalse(before-after);added=after-before;self.assertEqual(sum(added.values()),84);self.assertEqual({role for role,corners in added},{'primary_entrance_brown_leaf'})
            self.assertEqual(new.doc['meshes'][:-7],old.doc['meshes']);self.assertEqual(new.doc['materials'],old.doc['materials']);self.assertEqual(new.doc['images'],old.doc['images']);self.assertEqual(binary(new.path)[:len(binary(old.path))],binary(old.path))
            for image in old.doc['images']:self.assertEqual(bytes(new.view(image['bufferView'])[0]),bytes(old.view(image['bufferView'])[0]))
            norm=copy.deepcopy(new.doc);norm['nodes']=norm['nodes'][:-7];norm['nodes'][0]['children']=norm['nodes'][0]['children'][:-7];norm['nodes'][0]['extras'].pop('door_closure92')
            for key in ('meshes','bufferViews','accessors','buffers'):norm[key]=copy.deepcopy(old.doc[key])
            self.assertEqual(norm,old.doc)

    def test_previous_top79_STOP_canonical14(self):
        c=self.c
        for row in c['before91_models']:self.assertEqual(sha(row['path']),row['sha256'])
        for key in ('reference','top_approval','previous_delivery'):self.assertEqual(sha(c[key]),c[key+'_sha256'])
        previous=json.loads(Path(c['previous_delivery']).read_text())
        for p,digest in previous['sources'].items():self.assertEqual(sha(p),digest)
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),c['STOP_sha256'])
        canonical=json.loads((BASE.parent/'review-64/final-review-64.json').read_text())
        for row in canonical['records']:self.assertEqual(sha(row['model']),row['model_sha256'])
        self.assertEqual(len(canonical['protected_models']),14)
        for p,digest in canonical['protected_models'].items():self.assertEqual(sha(p),digest)


if __name__=='__main__':
    suite=unittest.TestSuite([Seals92('test_nominal7solids_block_gaps_with_normals_and_real_front_coverage')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(Seals92)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
