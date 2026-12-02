"""115 independent marked void/rim-wall contract and untouched-resource checks."""
from pathlib import Path
from collections import Counter
import copy,hashlib,json,runpy,sys,unittest
from unittest.mock import patch
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment115';RED='--baseline' in sys.argv
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:g=runpy.run_path(str(Path(__file__).with_name('test_panel96.py')))
finally:sys.argv=saved
h=g['h'];ids=g['ids'];arr=g['arr'];tri=g['tri'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def probe(t,x,z):return h.ray((x,4.30,z),(0,-1,0),t.tolist())


def clear_body(t):return all(not probe(t,x,z) for x in (8.07,8.09,8.12) for z in (4.505,4.54,4.58,4.62))


def binary(p):
    b=p.read_bytes();n=int.from_bytes(b[12:16],'little');return b[28+n:]


class RaisedRim115(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=json.loads((OUT/'claim.json').read_text());cls.items=[]
        for row in cls.c['source_models']:
            old=h.Audit(Path(row['path']));new=h.Audit(Path(row['path']) if RED else OUT/'candidate'/row['case']/Path(row['path']).name)
            for a in (old,new):assert not a.run()['errors']
            cls.items.append((old,new))

    def test_continuous_body_and_only_raised_rim_controls(self):
        def filled(t):return all(probe(t,x,z) for x in (8.065,8.07,8.08) for z in (4.505,4.54,4.58,4.62))
        for old,new in self.items:
            a=tri(old,old.doc['meshes'][136]['primitives'][0]);b=tri(new,new.doc['meshes'][136]['primitives'][0]);self.assertTrue(filled(b),'114notch still present');self.assertFalse(filled(a))
            for z in (4.505,4.54,4.58):
                body=probe(b,8.07,z);rim=probe(b,8.10,z);self.assertTrue(body and rim);dy=body[0]-rim[0];self.assertGreater(dy,.0038);self.assertLess(dy,.0052)
            for x in (8.065,8.07,8.08):
                hit=h.ray((x,4.03,5),(0,0,-1),b.tolist());self.assertTrue(hit);self.assertAlmostEqual(5-hit[0],4.66,delta=5e-7)
            hit=h.ray((8.10,4.03,5),(0,0,-1),b.tolist());self.assertTrue(hit);self.assertAlmostEqual(5-hit[0],4.664,delta=5e-7)
            missing=b[b[:,:,0].max(axis=1)>8.086];self.assertFalse(filled(missing),'Body-removal control not detected')
            outer=b[(b[:,:,0]>float(np.float32(8.085))).all(axis=1)];self.assertTrue(len(outer));self.assertGreater(outer[:,:,1].max(),float(np.float32(4.056)));self.assertLessEqual(b[:,:,0].max(),float(np.float32(8.122)))

    def test_closed_shell_normals_bounds_and_left_center_surfaces(self):
        for old,new in self.items:
            p=new.doc['meshes'][136]['primitives'][0];t=tri(new,p);self.assertEqual(t.shape,(428,3,3));edges=Counter((tuple(a),tuple(b)) for f in t for a,b in zip(f,np.roll(f,-1,axis=0)));self.assertTrue(all(v==1 and edges[(b,a)]==1 for (a,b),v in edges.items()));v=t.astype(float);cross=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);self.assertTrue((np.linalg.norm(cross,axis=1)>1e-10).all());norm=arr(new,p,'NORMAL')[ids(new,p)];self.assertTrue(np.allclose(norm,cross[:,None,:]/np.linalg.norm(cross,axis=1)[:,None,None],rtol=0,atol=2e-7));vol=np.einsum('ij,ij->i',v[:,0],np.cross(v[:,1],v[:,2])).sum()/6;self.assertGreater(vol,.035);self.assertLess(vol,.036)
            oldt=tri(old,old.doc['meshes'][136]['primitives'][0]);self.assertTrue(np.array_equal(t.min(axis=(0,1))[[0,2]],oldt.min(axis=(0,1))[[0,2]]));self.assertEqual(t[:,:,1].min(),float(np.float32(4.005-.0045)));self.assertTrue(np.array_equal(t.max(axis=(0,1))[[1,2]],oldt.max(axis=(0,1))[[1,2]]));self.assertEqual(t[:,:,0].max(),float(np.float32(8.122)))
            for x in (6.86,6.9,7.5,8.04):
                for z in (4.18,4.50,4.60,4.65):
                    a,b=probe(oldt,x,z),probe(t,x,z);self.assertEqual(bool(a),bool(b))
                    if a:self.assertAlmostEqual(a[0],b[0],delta=5e-7)
            self.assertTrue(h.audit_tangent_basis(new)['passed'])

    def test_window_other_primitives_materials_all_images_exact113(self):
        for old,new in self.items:
            self.assertEqual(len(new.doc['meshes']),len(old.doc['meshes']));self.assertEqual(len(new.doc['meshes'][136]['primitives']),1)
            norm=copy.deepcopy(new.doc);norm['meshes'][136]=copy.deepcopy(old.doc['meshes'][136]);norm['nodes'][0]['extras'].pop('environment115')
            for k in ('accessors','bufferViews','buffers'):norm[k]=copy.deepcopy(old.doc[k])
            self.assertEqual(norm,old.doc);self.assertEqual(new.doc['accessors'][:len(old.doc['accessors'])],old.doc['accessors']);self.assertEqual(new.doc['bufferViews'][:len(old.doc['bufferViews'])],old.doc['bufferViews']);self.assertEqual(binary(new.path)[:len(binary(old.path))],binary(old.path));self.assertEqual(new.stats['triangles'],old.stats['triangles']-22);self.assertEqual(new.stats['degenerate_triangles'],0)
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
        mod=runpy.run_path(str(Path(__file__).with_name('build_environment115.py')));real=Path.read_text;fake=copy.deepcopy(c);target=OUT/'guard-no-write'
        def read(p,*a,**k):return json.dumps(fake) if p.resolve()==(OUT/'claim.json').resolve() else real(p,*a,**k)
        for missing in (None,*c['recipe_dependencies']):
            fake['recipe_dependencies']={} if missing is None else {p:v for p,v in c['recipe_dependencies'].items() if p!=missing}
            with patch.object(Path,'read_text',read),patch.dict('os.environ',{'ENVIRONMENT115_OUT':str(target)}):
                with self.assertRaisesRegex(AssertionError,'Missing recipe dependencies'):mod['main']()
            self.assertFalse(target.exists())


if __name__=='__main__':
    suite=unittest.TestSuite([RaisedRim115('test_continuous_body_and_only_raised_rim_controls')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(RaisedRim115)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
