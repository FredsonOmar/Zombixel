"""114 independent marked void/rim-wall contract and untouched-resource checks."""
from pathlib import Path
from collections import Counter
import copy,hashlib,json,runpy,sys,unittest
from unittest.mock import patch
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment114';RED='--baseline' in sys.argv
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:g=runpy.run_path(str(Path(__file__).with_name('test_panel96.py')))
finally:sys.argv=saved
h=g['h'];ids=g['ids'];arr=g['arr'];tri=g['tri'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def probe(t,x,z):return h.ray((x,4.30,z),(0,-1,0),t.tolist())


def clear_body(t):return all(not probe(t,x,z) for x in (8.07,8.09,8.12) for z in (4.505,4.54,4.58,4.62))


def binary(p):
    b=p.read_bytes();n=int.from_bytes(b[12:16],'little');return b[28+n:]


class RimOnly114(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=json.loads((OUT/'claim.json').read_text());cls.items=[]
        for row in cls.c['source_models']:
            old=h.Audit(Path(row['path']));new=h.Audit(Path(row['path']) if RED else OUT/'candidate'/row['case']/Path(row['path']).name)
            for a in (old,new):assert not a.run()['errors']
            cls.items.append((old,new))

    def test_marked_body_absent_only_outer_rim_reaches_wall_controls(self):
        for old,new in self.items:
            a=tri(old,old.doc['meshes'][136]['primitives'][0]);b=tri(new,new.doc['meshes'][136]['primitives'][0]);self.assertTrue(clear_body(b),'Marked body still extends from front to wall');self.assertFalse(clear_body(a))
            for x in (8.13,8.14,8.148):
                self.assertTrue(probe(b,x,4.5005),'Outer rim no longer reaches facade')
                self.assertFalse(probe(b,x,4.49),'Rim still extends behind wall outside opening')
            for x in (8.07,8.09,8.12):
                for z in (4.64,4.65):
                    p,q=probe(a,x,z),probe(b,x,z);self.assertTrue(p and q);self.assertAlmostEqual(p[0],q[0],delta=5e-7)
            block=np.array([[(8.06,4.053,4.50),(8.124,4.053,4.50),(8.124,4.053,4.631)],[(8.06,4.053,4.50),(8.124,4.053,4.631),(8.06,4.053,4.631)]]);self.assertFalse(clear_body(np.concatenate((b,block))),'Blocker not detected')

    def test_closed_shell_normals_bounds_and_left_center_surfaces(self):
        for old,new in self.items:
            p=new.doc['meshes'][136]['primitives'][0];t=tri(new,p);self.assertEqual(t.shape,(450,3,3));edges=Counter((tuple(a),tuple(b)) for f in t for a,b in zip(f,np.roll(f,-1,axis=0)));self.assertTrue(all(v==1 and edges[(b,a)]==1 for (a,b),v in edges.items()));v=t.astype(float);cross=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);self.assertTrue((np.linalg.norm(cross,axis=1)>1e-10).all());norm=arr(new,p,'NORMAL')[ids(new,p)];self.assertTrue(np.allclose(norm,cross[:,None,:]/np.linalg.norm(cross,axis=1)[:,None,None],rtol=0,atol=2e-7));vol=np.einsum('ij,ij->i',v[:,0],np.cross(v[:,1],v[:,2])).sum()/6;self.assertGreater(vol,.034);self.assertLess(vol,.035)
            oldt=tri(old,old.doc['meshes'][136]['primitives'][0]);self.assertTrue(np.array_equal(t.min(axis=(0,1)),oldt.min(axis=(0,1))));self.assertTrue(np.array_equal(t.max(axis=(0,1)),oldt.max(axis=(0,1))))
            for x in (6.86,6.9,7.5,8.04):
                for z in (4.18,4.50,4.60,4.65):
                    a,b=probe(oldt,x,z),probe(t,x,z);self.assertEqual(bool(a),bool(b))
                    if a:self.assertAlmostEqual(a[0],b[0],delta=5e-7)
            self.assertTrue(h.audit_tangent_basis(new)['passed'])

    def test_window_other_primitives_materials_all_images_exact113(self):
        for old,new in self.items:
            self.assertEqual(len(new.doc['meshes']),len(old.doc['meshes']));self.assertEqual(len(new.doc['meshes'][136]['primitives']),1)
            norm=copy.deepcopy(new.doc);norm['meshes'][136]=copy.deepcopy(old.doc['meshes'][136]);norm['nodes'][0]['extras'].pop('environment114')
            for k in ('accessors','bufferViews','buffers'):norm[k]=copy.deepcopy(old.doc[k])
            self.assertEqual(norm,old.doc);self.assertEqual(new.doc['accessors'][:len(old.doc['accessors'])],old.doc['accessors']);self.assertEqual(new.doc['bufferViews'][:len(old.doc['bufferViews'])],old.doc['bufferViews']);self.assertEqual(binary(new.path)[:len(binary(old.path))],binary(old.path));self.assertEqual(new.stats['triangles'],old.stats['triangles']+74);self.assertEqual(new.stats['degenerate_triangles'],0)
            for im in old.doc['images']:self.assertEqual(bytes(new.view(im['bufferView'])[0]),bytes(old.view(im['bufferView'])[0]))

    def test_claim_sources_previous_approval_canonical14_STOP_and_dependency_guards(self):
        c=self.c
        for k in ('source_delivery','accepted_window','reference'):self.assertEqual(sha(c[k]),c[k+'_sha256'])
        for row in c['source_models']:self.assertEqual(sha(row['path']),row['sha256'])
        for p,v in json.loads(Path(c['source_delivery']).read_text())['sources'].items():self.assertEqual(sha(p),v)
        for p,v in c['recipe_dependencies'].items():self.assertEqual(sha(p),v)
        for row in json.loads(Path(c['accepted_window']).read_text())['models']:self.assertEqual(sha(row['path']),row['sha256'])
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),c['STOP_sha256']);can=json.loads((ROOT/'output/soviet-housing-video-exterior/review-64/final-review-64.json').read_text())
        for p,v in can['protected_models'].items():self.assertEqual(sha(p),v)
        for row in can['records']:self.assertEqual(sha(row['model']),row['model_sha256'])
        mod=runpy.run_path(str(Path(__file__).with_name('build_environment114.py')));real=Path.read_text;fake=copy.deepcopy(c);target=OUT/'guard-no-write'
        def read(p,*a,**k):return json.dumps(fake) if p.resolve()==(OUT/'claim.json').resolve() else real(p,*a,**k)
        for missing in (None,*c['recipe_dependencies']):
            fake['recipe_dependencies']={} if missing is None else {p:v for p,v in c['recipe_dependencies'].items() if p!=missing}
            with patch.object(Path,'read_text',read),patch.dict('os.environ',{'ENVIRONMENT114_OUT':str(target)}):
                with self.assertRaisesRegex(AssertionError,'Missing recipe dependencies'):mod['main']()
            self.assertFalse(target.exists())


if __name__=='__main__':
    suite=unittest.TestSuite([RimOnly114('test_marked_body_absent_only_outer_rim_reaches_wall_controls')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(RimOnly114)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
