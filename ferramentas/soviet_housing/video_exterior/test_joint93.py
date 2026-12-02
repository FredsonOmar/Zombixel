"""Joint93 nominal actual-leaf contact, no third strip, outside/handle preservation."""
from pathlib import Path
import copy,hashlib,json,runpy,struct,sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'output/soviet-housing-video-exterior/review-65';OUT=BASE/'door-joint93'
RED='--baseline' in sys.argv
prior=runpy.run_path(str(Path(__file__).with_name('test_fidelity65.py')),run_name='joint93_checks');h=prior['h'];records=prior['records'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
parts91=runpy.run_path(str(Path(__file__).with_name('test_fit91.py')),run_name='joint93_parts');parts=parts91['parts'];array=parts91['array'];expanded=parts91['expanded']


def binary(path):
    data=Path(path).read_bytes();n=struct.unpack_from('<I',data,12)[0];return data[28+n:]


class Joint93(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=json.loads((OUT/'claim.json').read_text());cls.items=[]
        for row in cls.c['before92_models']:
            old=h.Audit(Path(row['path']));new=h.Audit(Path(row['path']) if RED else OUT/'candidate'/Path(row['path']).name)
            for obj in (old,new):
                result=obj.run()
                if result['errors']:raise AssertionError(result['errors'])
            cls.items.append((old,new))

    def test_two_actual_leaves_contact_atcentre_without_any92filler(self):
        for old,new in self.items:
            self.assertFalse([m for m in new.doc['meshes'] if m['name'].startswith('primary_door92_')]);self.assertFalse([n for n in new.doc['nodes'] if n['name'].startswith('primary_door92_')])
            right,left=parts(new);rp=array(new,right[0],'POSITION');lp=array(new,left[0],'POSITION')
            np.testing.assert_allclose(rp.min(axis=0),(7.5,.728,4.245),rtol=0,atol=1e-6);np.testing.assert_allclose(rp.max(axis=0),(8.178,2.724,4.295),rtol=0,atol=1e-6)
            np.testing.assert_allclose(lp.min(axis=0),(6.822,.728,4.245),rtol=0,atol=1e-6);np.testing.assert_allclose(lp.max(axis=0),(7.5,2.724,4.295),rtol=0,atol=1e-6)
            self.assertEqual(float(rp[:,0].min()),7.5);self.assertEqual(float(lp[:,0].max()),7.5)
            self.assertAlmostEqual(float(np.ptp(rp[:,0])),float(np.ptp(lp[:,0])),delta=1e-6)
            # Rays at the joining sidefaces in both directions prove actual leaf-to-leaf contact.
            rt=expanded(new,right[0],'POSITION');lt=expanded(new,left[0],'POSITION')
            for y in (.85,1.2,1.73,2.4,2.6):
                hits=h.ray((7.49,y,4.27),(1,0,0),rt);self.assertTrue(hits);self.assertAlmostEqual(hits[0],.01,delta=1e-6)
                hits=h.ray((7.51,y,4.27),(-1,0,0),lt);self.assertTrue(hits);self.assertAlmostEqual(hits[0],.01,delta=1e-6)
            for rp,lp in zip(right[:2],left[:2]):
                self.assertEqual(rp['material'],lp['material'])
                for key in rp['attributes']:
                    expected=expanded(new,rp,key)[:,[0,2,1]].astype(float).copy()
                    if key=='POSITION':expected[:,:,0]=15-expected[:,:,0]
                    elif key=='NORMAL':expected[:,:,0]*=-1
                    elif key=='TANGENT':expected[:,:,0]*=-1;expected[:,:,3]*=-1
                    np.testing.assert_allclose(expanded(new,lp,key),expected,rtol=0,atol=1e-6)
            # Centre-front seam comes from original edge bevel only, never an inserted plane.
            tri=np.concatenate([expanded(new,p,'POSITION') for p in right[:2]+left[:2]])
            for x in (7.498,7.4995,7.5005,7.502):
                hits=h.ray((x,1.2,4.6),(0,0,-1),tri);self.assertTrue(hits);self.assertGreater(4.6-hits[0],4.292)
            self.assertEqual(new.stats['degenerate_triangles'],0);self.assertTrue(h.audit_tangent_basis(new)['passed'])

    def test_only88leaftriangles_replaced_remove84patches_handlesandrestexact(self):
        for old,new in self.items:
            before,after=records(old),records(new);removed,added=before-after,after-before
            self.assertEqual(sum(removed.values()),172);self.assertEqual(sum(added.values()),88);self.assertEqual(after-added,before-removed)
            self.assertEqual({r for r,c in removed},{'primary_entrance_brown_leaf'});self.assertEqual({r for r,c in added},{'primary_entrance_brown_leaf'})
            oldr,oldl=parts(old);newr,newl=parts(new);self.assertEqual(oldr[2],newr[2]);self.assertEqual(oldl[2],newl[2])
            changed={id(p) for p in oldr[:2]+oldl[:2]}
            for i,m in enumerate(old.doc['meshes'][:-7]):
                for j,p in enumerate(m['primitives']):
                    if id(p) not in changed:self.assertEqual(new.doc['meshes'][i]['primitives'][j],p)
            self.assertEqual(new.doc['materials'],old.doc['materials']);self.assertEqual(new.doc['images'],old.doc['images']);self.assertEqual(binary(new.path)[:len(binary(old.path))],binary(old.path))
            for image in old.doc['images']:self.assertEqual(bytes(new.view(image['bufferView'])[0]),bytes(old.view(image['bufferView'])[0]))
            norm=copy.deepcopy(new.doc);norm['nodes'][0]['extras'].pop('door_joint93');norm['nodes'][0]['children']=copy.deepcopy(old.doc['nodes'][0]['children']);norm['nodes'].extend(copy.deepcopy(old.doc['nodes'][-7:]))
            for key in ('meshes','bufferViews','accessors','buffers'):norm[key]=copy.deepcopy(old.doc[key])
            self.assertEqual(norm,old.doc)

    def test_previous_top79_STOP_canonical14(self):
        c=self.c
        for row in c['before92_models']:self.assertEqual(sha(row['path']),row['sha256'])
        for key in ('reference','top_approval','previous_delivery'):self.assertEqual(sha(c[key]),c[key+'_sha256'])
        previous=json.loads(Path(c['previous_delivery']).read_text())
        for p,digest in previous['sources'].items():self.assertEqual(sha(p),digest)
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),c['STOP_sha256'])
        canonical=json.loads((BASE.parent/'review-64/final-review-64.json').read_text())
        for row in canonical['records']:self.assertEqual(sha(row['model']),row['model_sha256'])
        self.assertEqual(len(canonical['protected_models']),14)
        for p,digest in canonical['protected_models'].items():self.assertEqual(sha(p),digest)


if __name__=='__main__':
    suite=unittest.TestSuite([Joint93('test_two_actual_leaves_contact_atcentre_without_any92filler')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(Joint93)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
