"""Doorfit91 independent fit/containment/mirror and preservation checks."""
from pathlib import Path
from collections import Counter
import copy,hashlib,json,runpy,struct,sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'output/soviet-housing-video-exterior/review-65';OUT=BASE/'door-fit91'
RED='--baseline' in sys.argv
prior=runpy.run_path(str(Path(__file__).with_name('test_fidelity65.py')),run_name='fit91_checks');h=prior['h'];records=prior['records'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def parts(obj):
    mesh=lambda name:next(m for m in obj.doc['meshes'] if m['name']==name)
    right=[mesh('primary_entrance_brown_leaf')['primitives'][0],mesh('primary_right_leaf_inset89')['primitives'][0]];pull=[]
    for m in obj.doc['meshes']:
        for p in m['primitives']:
            if obj.doc['materials'][p['material']]['name']!='galvanized_steel':continue
            ps=np.asarray(obj.accessor(p['attributes']['POSITION'])[1]);ix=np.asarray(obj.accessor(p['indices'])[1]).reshape(-1,3);v=ps[ix].reshape(-1,3)
            if len(ix)==28 and (v[:,0]>7.44).all() and (v[:,0]<7.81).all() and (v[:,1]>1.3).all() and (v[:,1]<1.8).all() and (v[:,2]>4.27).all() and (v[:,2]<4.38).all():pull.append(p)
    assert len(pull)==1;right.extend(pull);return right,mesh('primary_left_mirrored_door90')['primitives']


def array(obj,pr,key):return np.asarray(obj.accessor(pr['attributes'][key])[1])

def expanded(obj,pr,key):return array(obj,pr,key)[np.asarray(obj.accessor(pr['indices'])[1]).reshape(-1,3)]


def binary(path):
    data=Path(path).read_bytes();n=struct.unpack_from('<I',data,12)[0];return data[28+n:]


class Fit91(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=json.loads((OUT/'claim.json').read_text());cls.items=[]
        for row in cls.c['before90_models']:
            old=h.Audit(Path(row['path']));new=h.Audit(Path(row['path']) if RED else OUT/'candidate'/Path(row['path']).name)
            for obj in (old,new):
                result=obj.run()
                if result['errors']:raise AssertionError(result['errors'])
            cls.items.append((old,new))

    def test_equal_fit_inside_jamb_and_raised_contained_attached_handles(self):
        for old,new in self.items:
            right,left=parts(new);rp=array(new,right[0],'POSITION');lp=array(new,left[0],'POSITION')
            np.testing.assert_allclose(rp.min(axis=0),(7.51,.75,4.245),rtol=0,atol=1e-6);np.testing.assert_allclose(rp.max(axis=0),(8.15,2.71,4.295),rtol=0,atol=1e-6)
            np.testing.assert_allclose(lp.min(axis=0),(6.85,.75,4.245),rtol=0,atol=1e-6);np.testing.assert_allclose(lp.max(axis=0),(7.49,2.71,4.295),rtol=0,atol=1e-6)
            self.assertAlmostEqual(float(np.ptp(rp[:,0])),float(np.ptp(lp[:,0])),delta=1e-6)
            self.assertGreater(float(lp[:,0].min()),6.825);self.assertLess(float(rp[:,0].max()),8.175)
            self.assertAlmostEqual(float(lp[:,0].min()-6.825),float(8.175-rp[:,0].max()),delta=1e-6)
            for leaves,pull,center in [(right[:2],right[2],7.65),(left[:2],left[2],7.35)]:
                vs=np.concatenate([array(new,p,'POSITION') for p in leaves]);handle=array(new,pull,'POSITION');lo=handle.min(axis=0);hi=handle.max(axis=0)
                np.testing.assert_allclose((lo+hi)/2,(center,1.73,4.308),rtol=0,atol=1e-6)
                self.assertGreater(float(lo[0]-vs[:,0].min()),.05);self.assertGreater(float(vs[:,0].max()-hi[0]),.05)
                self.assertAlmostEqual(float(lo[2]),4.288,delta=1e-6);self.assertAlmostEqual(float(hi[2]),4.328,delta=1e-6)
                triangles=np.concatenate([expanded(new,p,'POSITION') for p in leaves]);hits=h.ray((center,1.73,4.6),(0,0,-1),triangles);self.assertTrue(hits);surface=4.6-hits[0];self.assertLess(float(lo[2]),surface);self.assertGreater(float(hi[2]),surface)

    def test_mirror_all_attributes_resources_and_only144door_triangles_changed(self):
        for old,new in self.items:
            right,left=parts(new)
            self.assertEqual([new.doc['accessors'][p['indices']]['count']//3 for p in right],[26,18,28])
            for rp,lp in zip(right,left):
                self.assertEqual(rp['material'],lp['material'])
                for key in rp['attributes']:
                    expected=expanded(new,rp,key)[:,[0,2,1]].astype(float).copy()
                    if key=='POSITION':expected[:,:,0]=15-expected[:,:,0]
                    elif key=='NORMAL':expected[:,:,0]*=-1
                    elif key=='TANGENT':expected[:,:,0]*=-1;expected[:,:,3]*=-1
                    np.testing.assert_allclose(expanded(new,lp,key),expected,rtol=0,atol=1e-6)
            before,after=records(old),records(new);removed,added=before-after,after-before;self.assertEqual(sum(removed.values()),144);self.assertEqual(sum(added.values()),144)
            self.assertEqual(after-added,before-removed)
            for role,corners in list(removed)+list(added):
                self.assertIn(role,('primary_entrance_brown_leaf','galvanized_steel'))
                for c in corners:
                    x,y,z=dict(c)['POSITION'];self.assertTrue(6.70<x<8.19 and .74<y<2.72 and 4.24<z<4.38)
            # Compare every non-door mesh/primitive exactly, not just broad spatial bounds.
            oldr,oldl=parts(old);changed=[id(p) for p in oldr+oldl]
            for i,m in enumerate(old.doc['meshes']):
                for j,p in enumerate(m['primitives']):
                    if id(p) not in changed:self.assertEqual(new.doc['meshes'][i]['primitives'][j],p)
            self.assertEqual(new.doc['materials'],old.doc['materials']);self.assertEqual(new.doc['images'],old.doc['images']);self.assertEqual(binary(new.path)[:len(binary(old.path))],binary(old.path))
            for image in old.doc['images']:self.assertEqual(bytes(new.view(image['bufferView'])[0]),bytes(old.view(image['bufferView'])[0]))
            norm=copy.deepcopy(new.doc);norm['nodes'][0]['extras'].pop('door_fit91')
            for key in ('meshes','bufferViews','accessors','buffers'):norm[key]=copy.deepcopy(old.doc[key])
            self.assertEqual(norm,old.doc);self.assertEqual(new.stats['degenerate_triangles'],0);self.assertTrue(h.audit_tangent_basis(new)['passed'])

    def test_previous_top79_STOP_canonical14(self):
        c=self.c
        for row in c['before90_models']:self.assertEqual(sha(row['path']),row['sha256'])
        for key in ('reference','top_approval','previous_delivery'):self.assertEqual(sha(c[key]),c[key+'_sha256'])
        previous=json.loads(Path(c['previous_delivery']).read_text())
        for p,digest in previous['sources'].items():self.assertEqual(sha(p),digest)
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),c['STOP_sha256'])
        canonical=json.loads((BASE.parent/'review-64/final-review-64.json').read_text())
        for row in canonical['records']:self.assertEqual(sha(row['model']),row['model_sha256'])
        self.assertEqual(len(canonical['protected_models']),14)
        for p,digest in canonical['protected_models'].items():self.assertEqual(sha(p),digest)


if __name__=='__main__':
    suite=unittest.TestSuite([Fit91('test_equal_fit_inside_jamb_and_raised_contained_attached_handles')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(Fit91)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
