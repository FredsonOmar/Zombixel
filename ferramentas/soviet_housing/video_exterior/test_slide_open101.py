"""Open101 exact rigid translation, assembly clear aperture and preservation."""
from pathlib import Path
import copy,hashlib,json,runpy,sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/sliding-window101/open-inspection'
RED='--baseline' in sys.argv
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:helpers=runpy.run_path(str(Path(__file__).with_name('test_panel96.py')))
finally:sys.argv=saved
h=helpers['h'];arr=helpers['arr'];ids=helpers['ids'];tri=helpers['tri'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


class Open101(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=json.loads((OUT/'claim.json').read_text());cls.old=h.Audit(Path(cls.c['source']['path']));cls.new=h.Audit(Path(cls.c['source']['path']) if RED else OUT/'candidate/bloco_baixo_video_envelhecido_janela_aberta.glb')
        for a in (cls.old,cls.new):assert not a.run()['errors']

    def test_actual_left_leaf_translation_and_clear_window_assembly_opening(self):
        old,new=self.old,self.new;assembly=[];moved=0
        for mi,m in enumerate(old.doc['meshes']):
            for pi,p in enumerate(m['primitives']):
                material=old.doc['materials'][p['material']]['name'];q=new.doc['meshes'][mi]['primitives'][pi]
                moving=m['name'].startswith('first_window101_left_') or material=='first_window98_left_glazing'
                if moving:
                    expected=tri(old,p).astype(float)+np.array((.380,0,0));np.testing.assert_allclose(tri(new,q),expected,rtol=0,atol=5e-7);moved+=len(expected)
                if m['name'].startswith('first_window101_') or material in ('first_window98_left_glazing','first_window98_right_glazing'):assembly.extend(tri(new,q).tolist())
        self.assertEqual(moved,108)
        # Test actual sash/glass/seal triangles, not wholebuilding's opaque backing.
        self.assertFalse(h.ray((7.15,4.72,4.6),(0,0,-1),assembly))
        self.assertFalse(h.ray((7.15,4.72,3.9),(0,0,1),assembly))
        self.assertTrue(h.ray((7.55,4.72,4.6),(0,0,-1),assembly))
        oldglass=next(p for m in old.doc['meshes'] for p in m['primitives'] if old.doc['materials'][p['material']]['name']=='first_window98_left_glazing')
        self.assertTrue(h.ray((7.15,4.72,4.6),(0,0,-1),tri(old,oldglass).tolist()))

    def test_gaskets_travel_with_leaf_and_every_nonposition_attribute_preserved(self):
        old,new=self.old,self.new
        for mi,m in enumerate(old.doc['meshes']):
            for pi,p in enumerate(m['primitives']):
                role=old.doc['materials'][p['material']]['name'];moving=m['name'].startswith('first_window101_left_') or role=='first_window98_left_glazing';seal=m['name']=='first_window101_visible_seals';q=new.doc['meshes'][mi]['primitives'][pi]
                if not moving and not seal:self.assertEqual(q,p);continue
                self.assertEqual(p['material'],q['material']);self.assertEqual(set(p['attributes']),set(q['attributes']))
                for key in p['attributes']:
                    a=arr(old,p,key)[ids(old,p)];b=arr(new,q,key)[ids(new,q)]
                    if key=='POSITION':
                        expected=a.astype(float).copy()
                        if seal:expected[:48,:,0]+=.380
                        else:expected[:,:,0]+=.380
                        np.testing.assert_allclose(b,expected,rtol=0,atol=5e-7)
                    else:np.testing.assert_array_equal(a,b)
        mi=next(i for i,m in enumerate(old.doc['meshes']) if m['name']=='first_window101_visible_seals');q=new.doc['meshes'][mi]['primitives'][0];t=tri(new,q)
        self.assertEqual(len(t),96);self.assertAlmostEqual(float(t[:48,:,0].min()),7.362,delta=5e-7);self.assertAlmostEqual(float(t[:48,:,0].max()),7.732,delta=5e-7)
        self.assertTrue(h.audit_tangent_basis(new)['passed']);self.assertEqual(new.stats['degenerate_triangles'],0)

    def test_only_selected_primitives_and_root_pose_metadata_changed(self):
        old,new=self.old,self.new;norm=copy.deepcopy(new.doc)
        for key in ('meshes','accessors','bufferViews','buffers'):norm[key]=copy.deepcopy(old.doc[key])
        norm['nodes'][0]['extras'].pop('sliding_open101_inspection');self.assertEqual(norm,old.doc)
        self.assertEqual(len(new.doc['meshes']),len(old.doc['meshes']));self.assertEqual(new.doc['materials'],old.doc['materials']);self.assertEqual(new.doc['images'],old.doc['images']);self.assertEqual(new.doc['accessors'][:len(old.doc['accessors'])],old.doc['accessors']);self.assertEqual(new.doc['bufferViews'][:len(old.doc['bufferViews'])],old.doc['bufferViews'])
        for image in old.doc['images']:self.assertEqual(bytes(new.view(image['bufferView'])[0]),bytes(old.view(image['bufferView'])[0]))
        def binary(p):
            b=p.read_bytes();size=int.from_bytes(b[12:16],'little');return b[28+size:]
        self.assertEqual(binary(new.path)[:len(binary(old.path))],binary(old.path));self.assertEqual(new.stats['triangles'],old.stats['triangles'])
        self.assertEqual(sha(self.c['source']['path']),self.c['source']['sha256']);self.assertEqual(sha(self.c['delivery']),self.c['delivery_sha256']);self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),self.c['STOP_sha256'])
        prior=json.loads(Path(self.c['delivery']).read_text())
        for p,dig in prior['sources'].items():self.assertEqual(sha(p),dig)


if __name__=='__main__':
    suite=unittest.TestSuite([Open101('test_actual_left_leaf_translation_and_clear_window_assembly_opening')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(Open101)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
