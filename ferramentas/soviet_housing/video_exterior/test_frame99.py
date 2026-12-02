"""Independent99 step/ray/closedprofile and exact98preservation checks."""
from pathlib import Path
from collections import Counter
import copy,hashlib,json,runpy,sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/window-frame99';RED='--baseline' in sys.argv
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:prior=runpy.run_path(str(Path(__file__).with_name('test_panel96.py')),run_name='frame99helpers')
finally:sys.argv=saved
h=prior['h'];arr=prior['arr'];ids=prior['ids'];tri=prior['tri'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def profile_spec():
    # Independent nominal values; not imported from producer or its claim.
    out={}
    for side,x,X in (('left',6.962,7.353),('right',7.368,8.037)):
        for edge,start,end in (('left',x,x+.024),('right',X-.024,X)):
            out[side+'_'+edge]=((start,4.082,4.150),(end,5.369,4.228),True,edge=='right')
        for edge,start,end in (('bottom',4.082,4.110),('top',5.341,5.369)):
            out[side+'_'+edge]=((x+.024,start,4.150),(X-.024,end,4.228),False,edge=='top')
    return out


class Frame99(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=json.loads((OUT/'claim.json').read_text());cls.items=[]
        for row in cls.c['source_models']:
            old=h.Audit(Path(row['path']));new=h.Audit(Path(row['path']) if RED else OUT/'candidate'/row['case']/Path(row['path']).name)
            for obj in (old,new):
                report=obj.run()
                if report['errors']:raise AssertionError(report['errors'])
            cls.items.append((old,new))

    def test_eight_actual_stepped_profiles_closed_oriented_and_recessed(self):
        spec=profile_spec()
        for old,new in self.items:
            meshes={m['name'][15:]:m for m in new.doc['meshes'] if m['name'].startswith('first_window99_')};self.assertEqual(set(meshes),set(spec))
            for name,(lo,hi,vertical,flipped) in spec.items():
                m=meshes[name];self.assertEqual(len(m['primitives']),1);p=m['primitives'][0];self.assertEqual(new.doc['materials'][p['material']]['name'],'primary_window_white_frames');t=tri(new,p);self.assertEqual(len(t),20);v=t.reshape(-1,3);np.testing.assert_array_equal(v.min(axis=0),np.float32(lo));np.testing.assert_array_equal(v.max(axis=0),np.float32(hi))
                edges=Counter(tuple(sorted((tuple(a),tuple(b)))) for f in t for a,b in zip(f,np.roll(f,-1,axis=0)));self.assertEqual(set(edges.values()),{2});self.assertEqual(len(set(map(tuple,v))),12)
                cross=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);normal=arr(new,p,'NORMAL')[ids(new,p)];self.assertTrue((np.einsum('ij,ikj->ik',cross,normal)>0).all())
                # Actual signedvolume compared against independent L section area.
                volume=float(np.einsum('ij,ij->i',t[:,0],np.cross(t[:,1],t[:,2])).sum()/6);w=hi[0]-lo[0] if vertical else hi[1]-lo[1];length=hi[1]-lo[1] if vertical else hi[0]-lo[0];nominal=(w*.078-w*.55*.043)*length;self.assertGreater(volume,0);self.assertAlmostEqual(volume,nominal,delta=2e-7)
                for fraction,backz in ((.2,4.150),(.8,4.193)):
                    f=1-fraction if flipped else fraction;point=(np.asarray(lo)+np.asarray(hi))/2;axis=0 if vertical else 1;point[axis]=lo[axis]+w*f;point[2]=4.10
                    hits=h.ray(tuple(point),(0,0,1),t.tolist());self.assertTrue(hits);self.assertAlmostEqual(4.10+hits[0],backz,delta=5e-7)
                    point[2]=4.30;hits=h.ray(tuple(point),(0,0,-1),t.tolist());self.assertTrue(hits);self.assertAlmostEqual(4.30-hits[0],4.228,delta=5e-7)
            # Nominal spine overlaps existing framebars in the appropriate direction;
            # legacyframeperimeter already verified unchanged below.
            frame=next(m for m in old.doc['meshes'] if m['name']=='primary_window_white_frames');surfaces=np.concatenate([tri(old,p) for p in frame['primitives']]).tolist()
            for x,y,direction in ((6.968,4.7,(-1,0,0)),(7.347,4.7,(1,0,0)),(7.374,4.7,(1,0,0)),(8.031,4.7,(1,0,0)),(7.15,4.088,(0,-1,0)),(7.15,5.362,(0,1,0)),(7.7,4.088,(0,-1,0)),(7.7,5.362,(0,1,0))):
                hits=h.ray((x,y,4.18),direction,surfaces);self.assertTrue(hits);self.assertLess(hits[0],.06)

    def test_every_oldtriangle_material_glass98_and40images_exact(self):
        for old,new in self.items:
            self.assertEqual(new.doc['meshes'][:-8],old.doc['meshes']);self.assertEqual(new.doc['materials'],old.doc['materials']);self.assertEqual(new.doc['images'],old.doc['images']);self.assertEqual(len(new.doc['images']),40)
            for image in old.doc['images']:self.assertEqual(bytes(new.view(image['bufferView'])[0]),bytes(old.view(image['bufferView'])[0]))
            self.assertEqual(new.doc['accessors'][:len(old.doc['accessors'])],old.doc['accessors']);self.assertEqual(new.doc['bufferViews'][:len(old.doc['bufferViews'])],old.doc['bufferViews'])
            def binary(obj):
                b=obj.path.read_bytes();n=int.from_bytes(b[12:16],'little');return b[28+n:]
            self.assertEqual(binary(new)[:len(binary(old))],binary(old))
            norm=copy.deepcopy(new.doc);norm['nodes']=norm['nodes'][:-8];norm['nodes'][0]['children']=norm['nodes'][0]['children'][:-8];norm['nodes'][0]['extras'].pop('first_window_frame99')
            for key in ('meshes','accessors','bufferViews','buffers'):norm[key]=copy.deepcopy(old.doc[key])
            self.assertEqual(norm,old.doc);self.assertTrue(h.audit_tangent_basis(new)['passed']);self.assertEqual(new.stats['degenerate_triangles'],0)

    def test_source_reference_scope_closures_canonical14_STOP(self):
        for row in self.c['source_models']:self.assertEqual(sha(row['path']),row['sha256'])
        for key in ('reference','secondary_reference','previous_delivery','top_approval','door_closure','cabinet_closure','canonical_receipt'):self.assertEqual(sha(self.c[key]),self.c[key+'_sha256'])
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),self.c['STOP_sha256'])
        for p,dig in json.loads(Path(self.c['previous_delivery']).read_text())['sources'].items():self.assertEqual(sha(p),dig)
        canonical=json.loads(Path(self.c['canonical_receipt']).read_text());self.assertEqual(len(canonical['protected_models']),14)
        for p,dig in canonical['protected_models'].items():self.assertEqual(sha(p),dig)
        for row in canonical['records']:self.assertEqual(sha(row['model']),row['model_sha256'])


if __name__=='__main__':
    suite=unittest.TestSuite([Frame99('test_eight_actual_stepped_profiles_closed_oriented_and_recessed')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(Frame99)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
