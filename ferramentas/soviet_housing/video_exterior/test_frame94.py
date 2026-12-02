"""Marked94frame: independent U coverage/Lsection void, exact93 preservation."""
from pathlib import Path
from collections import Counter
import copy,hashlib,json,runpy,struct,sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'output/soviet-housing-video-exterior/review-65';OUT=BASE/'door-frame94'
RED='--baseline' in sys.argv
prior=runpy.run_path(str(Path(__file__).with_name('test_fidelity65.py')),run_name='frame94_checks');h=prior['h'];records=prior['records'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def frame(obj):
    m=next((m for m in obj.doc['meshes'] if m['name']=='primary_door_Uframe94'),None)
    if m is None:return np.empty((0,3,3)),None
    assert len(m['primitives'])==1;p=m['primitives'][0];ps=np.asarray(obj.accessor(p['attributes']['POSITION'])[1]);ix=np.asarray(obj.accessor(p['indices'])[1]).reshape(-1,3);return ps[ix],p


def binary(path):
    data=Path(path).read_bytes();n=struct.unpack_from('<I',data,12)[0];return data[28+n:]


class Frame94(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=json.loads((OUT/'claim.json').read_text());cls.items=[]
        for row in cls.c['before93_models']:
            old=h.Audit(Path(row['path']));new=h.Audit(Path(row['path']) if RED else OUT/'candidate'/Path(row['path']).name)
            for obj in (old,new):
                result=obj.run()
                if result['errors']:raise AssertionError(result['errors'])
            cls.items.append((old,new))

    def test_user_marked_U_with_continuous_corners_Lsection_notcentrepatch(self):
        for old,new in self.items:
            tri,p=frame(new);self.assertEqual(len(tri),60);self.assertEqual(new.doc['materials'][p['material']]['name'],'primary_entrance_brown_leaf')
            np.testing.assert_array_equal(tri.min(axis=(0,1)),np.array((6.72,.718,4.185),dtype=np.float32));np.testing.assert_array_equal(tri.max(axis=(0,1)),np.array((8.28,2.82,4.515),dtype=np.float32))
            # Left/right front profiles and header, including both corners.
            samples=[(6.77,y) for y in (.74,1.,1.73,2.5,2.723,2.725,2.77)]+[(8.23,y) for y in (.74,1.,1.73,2.5,2.723,2.725,2.77)]+[(x,2.77) for x in (6.73,6.9,7.2,7.5,7.8,8.1,8.27)]
            for x,y in samples:
                hits=h.ray((x,y,4.8),(0,0,-1),tri);self.assertTrue(hits);self.assertAlmostEqual(4.8-hits[0],4.515,delta=1e-6)
            for x,y in [(7.5,1.73),(7.5,.8),(7.5,2.65),(6.83,1.2),(8.17,1.2),(7.5,.70)]:self.assertFalse(h.ray((x,y,4.8),(0,0,-1),tri))
            # The trim crosssection is L-shaped: depth return only at inner edge.
            self.assertFalse(h.ray((6.77,.5,4.3),(0,1,0),tri[:20]))
            self.assertFalse(h.ray((8.23,.5,4.3),(0,1,0),tri[20:40]))
            self.assertTrue(h.ray((6.813,.5,4.3),(0,1,0),tri[:20]))
            self.assertTrue(h.ray((8.187,.5,4.3),(0,1,0),tri[20:40]))
            self.assertFalse(h.ray((6.5,2.78,4.3),(1,0,0),tri[40:]))
            self.assertTrue(h.ray((6.5,2.73,4.3),(1,0,0),tri[40:]))
            # Three independently closed outward-oriented profile prisms.
            ps=np.asarray(new.accessor(p['attributes']['POSITION'])[1]);ix=np.asarray(new.accessor(p['indices'])[1]).reshape(-1,3);ns=np.asarray(new.accessor(p['attributes']['NORMAL'])[1])
            for k in range(3):
                ts=tri[k*20:(k+1)*20];edges=Counter()
                for t in ts:
                    for a,b in ((0,1),(1,2),(2,0)):edges[tuple(sorted((tuple(t[a]),tuple(t[b]))))]+=1
                self.assertEqual(set(edges.values()),{2});self.assertGreater(float(np.einsum('ij,ij->i',ts[:,0],np.cross(ts[:,1],ts[:,2])).sum()/6),0)
            for ids,t in zip(ix,tri):
                n=np.cross(t[1]-t[0],t[2]-t[0]);n/=np.linalg.norm(n);self.assertTrue((ns[ids]@n>.999).all())
            self.assertEqual(new.stats['degenerate_triangles'],0);self.assertTrue(h.audit_tangent_basis(new)['passed'])

    def test_only_oldframe84_replaced_by60_leafhandlejoint93_exact(self):
        for old,new in self.items:
            before,after=records(old),records(new);removed,added=before-after,after-before;self.assertEqual(sum(removed.values()),84);self.assertEqual(sum(added.values()),60);self.assertEqual(after-added,before-removed)
            self.assertEqual({r for r,c in removed},{'primary_entrance_brown_leaf'});self.assertEqual({r for r,c in added},{'primary_entrance_brown_leaf'})
            target=next(i for i,m in enumerate(old.doc['meshes']) if m['name']=='primary_door_frame88')
            for i,m in enumerate(old.doc['meshes']):
                if i!=target:self.assertEqual(new.doc['meshes'][i],m)
            self.assertEqual(new.doc['materials'],old.doc['materials']);self.assertEqual(new.doc['images'],old.doc['images']);self.assertEqual(binary(new.path)[:len(binary(old.path))],binary(old.path))
            for image in old.doc['images']:self.assertEqual(bytes(new.view(image['bufferView'])[0]),bytes(old.view(image['bufferView'])[0]))
            norm=copy.deepcopy(new.doc);norm['meshes'][target]=copy.deepcopy(old.doc['meshes'][target]);ni=next(i for i,n in enumerate(old.doc['nodes']) if n.get('mesh')==target);norm['nodes'][ni]=copy.deepcopy(old.doc['nodes'][ni]);norm['nodes'][0]['extras'].pop('door_frame94')
            for key in ('bufferViews','accessors','buffers'):norm[key]=copy.deepcopy(old.doc[key])
            self.assertEqual(norm,old.doc);self.assertFalse([m for m in new.doc['meshes'] if m['name'].startswith('primary_door92_')])

    def test_markedreference_previous_top79_STOP_canonical14(self):
        c=self.c
        for row in c['before93_models']:self.assertEqual(sha(row['path']),row['sha256'])
        for key in ('reference','marked_reference','top_approval','previous_delivery'):self.assertEqual(sha(c[key]),c[key+'_sha256'])
        previous=json.loads(Path(c['previous_delivery']).read_text())
        for p,digest in previous['sources'].items():self.assertEqual(sha(p),digest)
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),c['STOP_sha256'])
        canonical=json.loads((BASE.parent/'review-64/final-review-64.json').read_text())
        for row in canonical['records']:self.assertEqual(sha(row['model']),row['model_sha256'])
        self.assertEqual(len(canonical['protected_models']),14)
        for p,digest in canonical['protected_models'].items():self.assertEqual(sha(p),digest)


if __name__=='__main__':
    suite=unittest.TestSuite([Frame94('test_user_marked_U_with_continuous_corners_Lsection_notcentrepatch')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(Frame94)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
