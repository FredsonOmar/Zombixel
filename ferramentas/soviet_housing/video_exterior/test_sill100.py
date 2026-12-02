"""Independent100 sill section/rays/neighborpreservation/exportedattributes."""
from pathlib import Path
from collections import Counter
import copy,hashlib,json,runpy,sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/window-sill100';RED='--baseline' in sys.argv
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:prior=runpy.run_path(str(Path(__file__).with_name('test_panel96.py')),run_name='sill100helpers')
finally:sys.argv=saved
h=prior['h'];arr=prior['arr'];ids=prior['ids'];tri=prior['tri'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


class Sill100(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=json.loads((OUT/'claim.json').read_text());cls.items=[]
        for row in cls.c['source_models']:
            old=h.Audit(Path(row['path']));new=h.Audit(Path(row['path']) if RED else OUT/'candidate'/row['case']/Path(row['path']).name)
            for obj in (old,new):
                report=obj.run()
                if report['errors']:raise AssertionError(report['errors'])
            cls.items.append((old,new))

    def test_actual_sloped_sill_and_thin_frontlip_closednormals(self):
        # Fixed nominal crosssection not imported from construction/claim.
        poly=((4.005,4.17),(4.075,4.17),(4.052,4.442),(4.052,4.47),(4.015,4.47),(4.005,4.452))
        expected={(float(np.float32(x)),float(np.float32(y)),float(np.float32(z))) for x in (6.85,8.15) for y,z in poly}
        for old,new in self.items:
            meshes=[m for m in new.doc['meshes'] if m['name']=='first_window_sill100'];self.assertEqual(len(meshes),1);self.assertEqual(len(meshes[0]['primitives']),1);p=meshes[0]['primitives'][0];t=tri(new,p);self.assertEqual(len(t),20);self.assertEqual(set(map(tuple,t.reshape(-1,3))),expected)
            self.assertEqual(new.doc['materials'][p['material']]['name'],'primary_window_white_frames');edges=Counter(tuple(sorted((tuple(a),tuple(b)))) for f in t for a,b in zip(f,np.roll(f,-1,axis=0)));self.assertEqual(set(edges.values()),{2})
            cross=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);n=arr(new,p,'NORMAL')[ids(new,p)];self.assertTrue((np.einsum('ij,ikj->ik',cross,n)>0).all());vol=float(np.einsum('ij,ij->i',t[:,0],np.cross(t[:,1],t[:,2])).sum()/6);area=abs(sum(poly[i][0]*poly[(i+1)%6][1]-poly[(i+1)%6][0]*poly[i][1] for i in range(6)))/2;self.assertAlmostEqual(vol,area*1.3,delta=4e-7);self.assertGreater(vol,0)
            for x in (6.9,7.2,7.5,7.8,8.1):
                for z in (4.185,4.27,4.40,4.455):
                    hit=h.ray((x,4.2,z),(0,-1,0),t.tolist());self.assertTrue(hit);height=4.075-(z-4.17)*.023/.272 if z<4.442 else 4.052;self.assertAlmostEqual(4.2-hit[0],height,delta=7e-7)
            # Frontface is thinner than fullback; existingframe+glass not shortened.
            for y in (4.02,4.045):
                hit=h.ray((7.5,y,4.6),(0,0,-1),t.tolist());self.assertTrue(hit);self.assertAlmostEqual(4.6-hit[0],4.47,delta=5e-7)
            hit=h.ray((7.5,4.065,4.6),(0,0,-1),t.tolist());self.assertTrue(hit);self.assertLess(4.6-hit[0],4.30)

    def test_only28old_silltrianglesremoved_allotherattributes_materials40imagesexact(self):
        for old,new in self.items:
            self.assertEqual(len(new.doc['meshes']),len(old.doc['meshes'])+1)
            for mi,m in enumerate(old.doc['meshes']):
                nm=new.doc['meshes'][mi];self.assertEqual(nm['name'],m['name'])
                for pi,p in enumerate(m['primitives']):
                    q=nm['primitives'][pi]
                    if (mi,pi)!=(37,0):self.assertEqual(q,p);continue
                    mask=np.ones(len(ids(old,p)),dtype=bool);mask[728:756]=False;np.testing.assert_array_equal(ids(new,q),ids(old,p)[mask]);self.assertEqual({k:v for k,v in q.items() if k!='indices'},{k:v for k,v in p.items() if k!='indices'})
                    # Same material framebevels604/605 lie inside AABB but stay active.
                    actual=set(map(tuple,ids(new,q)));self.assertIn(tuple(ids(old,p)[604]),actual);self.assertIn(tuple(ids(old,p)[605]),actual)
                    removed=tri(old,p)[728:756];np.testing.assert_array_equal(removed.min(axis=(0,1)),np.float32((6.85,4.005,4.17)));np.testing.assert_array_equal(removed.max(axis=(0,1)),np.float32((8.15,4.075,4.47)))
            self.assertEqual(new.doc['materials'],old.doc['materials']);self.assertEqual(new.doc['images'],old.doc['images']);self.assertEqual(len(new.doc['images']),40)
            for image in old.doc['images']:self.assertEqual(bytes(new.view(image['bufferView'])[0]),bytes(old.view(image['bufferView'])[0]))
            self.assertEqual(new.doc['accessors'][:len(old.doc['accessors'])],old.doc['accessors']);self.assertEqual(new.doc['bufferViews'][:len(old.doc['bufferViews'])],old.doc['bufferViews'])
            def binary(obj):
                b=obj.path.read_bytes();n=int.from_bytes(b[12:16],'little');return b[28+n:]
            self.assertEqual(binary(new)[:len(binary(old))],binary(old));norm=copy.deepcopy(new.doc);norm['nodes']=norm['nodes'][:-1];norm['nodes'][0]['children']=norm['nodes'][0]['children'][:-1];norm['nodes'][0]['extras'].pop('first_window_sill100')
            for key in ('meshes','accessors','bufferViews','buffers'):norm[key]=copy.deepcopy(old.doc[key])
            self.assertEqual(norm,old.doc);self.assertTrue(h.audit_tangent_basis(new)['passed']);self.assertEqual(new.stats['degenerate_triangles'],0)

    def test_sources_reference_scope_closures_canonical14_STOP(self):
        for row in self.c['source_models']:self.assertEqual(sha(row['path']),row['sha256'])
        for key in ('reference','secondary_reference','previous_delivery','top_approval','door_closure','cabinet_closure','canonical_receipt'):self.assertEqual(sha(self.c[key]),self.c[key+'_sha256'])
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),self.c['STOP_sha256'])
        for p,dig in json.loads(Path(self.c['previous_delivery']).read_text())['sources'].items():self.assertEqual(sha(p),dig)
        canonical=json.loads(Path(self.c['canonical_receipt']).read_text());self.assertEqual(len(canonical['protected_models']),14)
        for p,dig in canonical['protected_models'].items():self.assertEqual(sha(p),dig)
        for row in canonical['records']:self.assertEqual(sha(row['model']),row['model_sha256'])


if __name__=='__main__':
    suite=unittest.TestSuite([Sill100('test_actual_sloped_sill_and_thin_frontlip_closednormals')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(Sill100)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
