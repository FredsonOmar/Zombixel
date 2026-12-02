"""102 independent equal-width and preservation checks on closed/open exports."""
from pathlib import Path
from collections import Counter
import copy,hashlib,json,runpy,sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/equal-window102';RED='--baseline' in sys.argv
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:helpers=runpy.run_path(str(Path(__file__).with_name('test_panel96.py')))
finally:sys.argv=saved
h=helpers['h'];arr=helpers['arr'];ids=helpers['ids'];tri=helpers['tri'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def slots(a,side):
    return [(mi,pi,p) for mi,m in enumerate(a.doc['meshes']) for pi,p in enumerate(m['primitives']) if m['name'].startswith('first_window101_'+side+'_') or a.doc['materials'][p['material']]['name']=='first_window98_'+side+'_glazing']


def dimensions(a):
    result={}
    for side in ('left','right'):
        ps=np.concatenate([tri(a,p).reshape(-1,3) for _,_,p in slots(a,side) if a.doc['materials'][p['material']]['name']=='primary_window_white_frames']);glass=next(p for _,_,p in slots(a,side) if a.doc['materials'][p['material']]['name']=='first_window98_'+side+'_glazing');v=tri(a,glass)
        result[side]={'lo':ps.min(axis=0),'hi':ps.max(axis=0),'glass_lo':v.min(axis=(0,1)),'glass_hi':v.max(axis=(0,1))}
    return result


def equal_widths(d):
    for key in ('lo','glass_lo'):
        hi='hi' if key=='lo' else 'glass_hi';assert abs(float(d['left'][hi][0]-d['left'][key][0])-float(d['right'][hi][0]-d['right'][key][0]))<1e-6


class Equal102(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=json.loads((OUT/'claim.json').read_text());cls.old=h.Audit(Path(cls.c['source']['path']));assert not cls.old.run()['errors'];cls.items={}
        for case in ('closed','open'):
            p=Path(cls.c['source']['path']) if RED else OUT/'candidate'/case/'bloco_baixo_video_envelhecido.glb';a=h.Audit(p);assert not a.run()['errors'];cls.items[case]=a

    def test_same_sash_and_glass_widths_closed_and_open(self):
        for case,a in self.items.items():
            d=dimensions(a);equal_widths(d)
            for side,x,X,g,G,z,Z in (('left',6.942,7.525,6.980,7.483,4.125,4.183),('right',7.475,8.058,7.517,8.020,4.189,4.247)):
                dx=.380 if case=='open' and side=='left' else 0
                np.testing.assert_allclose(d[side]['lo'],(x+dx,4.06,z),rtol=0,atol=5e-7);np.testing.assert_allclose(d[side]['hi'],(X+dx,5.39,Z),rtol=0,atol=5e-7)
                self.assertAlmostEqual(float(d[side]['hi'][0]-d[side]['lo'][0]),.583,delta=1e-6);self.assertAlmostEqual(float(d[side]['glass_hi'][0]-d[side]['glass_lo'][0]),.503,delta=1e-6)
                self.assertAlmostEqual(float(d[side]['glass_lo'][0]),g+dx,delta=5e-7);self.assertAlmostEqual(float(d[side]['glass_hi'][0]),G+dx,delta=5e-7)
            if case=='closed':
                self.assertAlmostEqual(float((d['left']['hi'][0]+d['right']['lo'][0])/2),7.5,delta=1e-6);self.assertAlmostEqual(float(d['left']['hi'][0]-d['right']['lo'][0]),.05,delta=1e-6)
            mutated=copy.deepcopy(d);mutated['left']['hi'][0]-=.1
            with self.assertRaises(AssertionError):equal_widths(mutated)

    def test_profile_shells_depth_and_partial_open_aperture(self):
        for case,a in self.items.items():
            for side in ('left','right'):
                for _,_,p in slots(a,side):
                    if a.doc['materials'][p['material']]['name']!='primary_window_white_frames':continue
                    t=tri(a,p);self.assertEqual(len(t),20);edges=Counter(tuple(sorted((tuple(u),tuple(v)))) for f in t for u,v in zip(f,np.roll(f,-1,axis=0)));self.assertEqual(set(edges.values()),{2});normal=arr(a,p,'NORMAL')[ids(a,p)];cross=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);self.assertTrue((np.einsum('ij,ikj->ik',cross,normal)>0).all())
            d=dimensions(a);self.assertGreater(float(d['right']['lo'][2]-d['left']['hi'][2]),.005);self.assertTrue(h.audit_tangent_basis(a)['passed']);self.assertEqual(a.stats['degenerate_triangles'],0)
        assembly=lambda a:[t for m in a.doc['meshes'] for p in m['primitives'] if m['name'].startswith('first_window101_') or a.doc['materials'][p['material']]['name'].startswith('first_window98_') for t in tri(a,p).tolist()]
        self.assertFalse(h.ray((7.15,4.72,4.6),(0,0,-1),assembly(self.items['open'])));self.assertTrue(h.ray((7.15,4.72,4.6),(0,0,-1),assembly(self.items['closed'])))

    def test_open_is_same_equal_assembly_translated_with_its_seals(self):
        a,b=self.items['closed'],self.items['open'];changed=set((mi,pi) for mi,pi,p in slots(a,'left'));smi=next(i for i,m in enumerate(a.doc['meshes']) if m['name']=='first_window101_visible_seals')
        for mi,m in enumerate(a.doc['meshes']):
            for pi,p in enumerate(m['primitives']):
                q=b.doc['meshes'][mi]['primitives'][pi]
                if (mi,pi) not in changed and mi!=smi:self.assertEqual(p,q);continue
                for key in p['attributes']:
                    expected=arr(a,p,key)[ids(a,p)].astype(float);actual=arr(b,q,key)[ids(b,q)]
                    if key=='POSITION':
                        if mi==smi:expected[:48,:,0]+=.380
                        else:expected[:,:,0]+=.380
                        np.testing.assert_allclose(actual,expected,rtol=0,atol=5e-7)
                    else:np.testing.assert_array_equal(actual,expected)

    def test_outside_scope_and_source_history_exact(self):
        old=self.old;changed=set((mi,pi) for side in ('left','right') for mi,pi,p in slots(old,side));smi=next(i for i,m in enumerate(old.doc['meshes']) if m['name']=='first_window101_visible_seals');changed.add((smi,0))
        for a in self.items.values():
            for mi,m in enumerate(old.doc['meshes']):
                for pi,p in enumerate(m['primitives']):
                    if (mi,pi) not in changed:self.assertEqual(a.doc['meshes'][mi]['primitives'][pi],p)
            norm=copy.deepcopy(a.doc);norm['nodes'][0]['extras'].pop('equal_window102')
            for key in ('meshes','accessors','bufferViews','buffers'):norm[key]=copy.deepcopy(old.doc[key])
            self.assertEqual(norm,old.doc);self.assertEqual(a.doc['materials'],old.doc['materials']);self.assertEqual(a.doc['images'],old.doc['images']);self.assertEqual(a.doc['accessors'][:len(old.doc['accessors'])],old.doc['accessors']);self.assertEqual(a.doc['bufferViews'][:len(old.doc['bufferViews'])],old.doc['bufferViews']);self.assertEqual(a.stats['triangles'],old.stats['triangles'])
            for im in old.doc['images']:self.assertEqual(bytes(a.view(im['bufferView'])[0]),bytes(old.view(im['bufferView'])[0]))
            def binary(p):
                b=p.read_bytes();n=int.from_bytes(b[12:16],'little');return b[28+n:]
            self.assertEqual(binary(a.path)[:len(binary(old.path))],binary(old.path))
        for key in ('previous_delivery','previous_open_delivery'):self.assertEqual(sha(self.c[key]),self.c[key+'_sha256'])
        self.assertEqual(sha(self.c['source']['path']),self.c['source']['sha256']);self.assertEqual(sha(self.c['previous_open_model']['path']),self.c['previous_open_model']['sha256']);self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),self.c['STOP_sha256'])
        for p,dig in json.loads(Path(self.c['previous_delivery']).read_text())['sources'].items():self.assertEqual(sha(p),dig)
        can=json.loads((ROOT/'output/soviet-housing-video-exterior/review-64/final-review-64.json').read_text())
        for p,dig in can['protected_models'].items():self.assertEqual(sha(p),dig)
        for row in can['records']:self.assertEqual(sha(row['model']),row['model_sha256'])


if __name__=='__main__':
    suite=unittest.TestSuite([Equal102('test_same_sash_and_glass_widths_closed_and_open')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(Equal102)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
