"""110 dedicated normal and exact unchanged geometry/finish, shared oracle disclosed."""
from pathlib import Path
import copy,hashlib,io,json,runpy,sys,unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment110';RED='--baseline' in sys.argv
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:g=runpy.run_path(str(Path(__file__).with_name('test_panel96.py')))
finally:sys.argv=saved
h=g['h'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def image(a,index):
    im=Image.open(io.BytesIO(bytes(a.view(a.doc['images'][index]['bufferView'])[0])));im.load();return im


def binary(p):
    b=p.read_bytes();n=int.from_bytes(b[12:16],'little');assert n%4==0 and len(b)%4==0;return b[28+n:]


class GranularNormal110(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=json.loads((OUT/'claim.json').read_text());cls.items=[]
        for row in cls.c['source_models']:
            old=h.Audit(Path(row['path']));new=h.Audit(Path(row['path']) if RED else OUT/'candidate'/row['case']/Path(row['path']).name)
            for a in (old,new):assert not a.run()['errors']
            cls.items.append((old,new))

    def test_dedicated_normal_binding_no_return104_or_color_change(self):
        for old,new in self.items:
            self.assertEqual(new.doc['materials'][74]['normalTexture'],{'index':43,'texCoord':0,'scale':1.0});self.assertEqual(new.doc['materials'][75],old.doc['materials'][75]);self.assertEqual([(i,j) for i,m in enumerate(new.doc['meshes']) for j,p in enumerate(m['primitives']) if p['material']==74],[(1,1)]);self.assertEqual([(i,m['normalTexture']['index']) for i,m in enumerate(new.doc['materials']) if m.get('normalTexture',{}).get('index')==43],[(74,43)]);self.assertEqual(new.doc['textures'][43],{'name':'first_window_granular110_authored_normal','source':43,'sampler':8});self.assertEqual(new.doc['samplers'][8]['wrapS'],10497);self.assertEqual(new.doc['samplers'][8]['wrapT'],10497)

    def test_normal_raster_finite_forward_unit_balanced_and_not_flat(self):
        for old,new in self.items:
            im=image(new,43);self.assertEqual(im.size,(2048,2048));self.assertEqual(im.mode,'RGB');a=np.asarray(im).astype(float);n=a/127.5-1;length=np.linalg.norm(n,axis=2);self.assertLess(float(np.abs(length-1).max()),.015);self.assertGreater(float(n[:,:,2].min()),.40);self.assertLess(float(np.max(np.abs(n[:,:,:2].mean(axis=(0,1))))),.01);self.assertGreater(float(a[:,:,:2].std()),8);self.assertGreater(float(np.abs(a[:,:,:2]-np.roll(a[:,:,:2],1,axis=1)).mean()),3)
            # Periodic construction need not have identical edge texels, but the seam
            # jump must be comparable to internal adjacent-texel variation.
            jump=np.abs(a[:,0,:2]-a[:,-1,:2]).mean()+np.abs(a[0,:,:2]-a[-1,:,:2]).mean();internal=np.abs(a[:,:,:2]-np.roll(a[:,:,:2],1,axis=1)).mean()+np.abs(a[:,:,:2]-np.roll(a[:,:,:2],1,axis=0)).mean();self.assertLess(float(jump),float(internal)*1.30)

    def test_shared_source_normal_oracle_is_recipe_check_not_reference_truth(self):
        expected=runpy.run_path(str(Path(__file__).with_name('surface_environment110.py')))['normal_grain']();expected=np.asarray(expected)
        for old,new in self.items:self.assertTrue(np.array_equal(expected,np.asarray(image(new,43))))

    def test_complete_doc_and_binary_oldpayloads_except_declared_normalbinding_exact(self):
        for old,new in self.items:
            norm=copy.deepcopy(new.doc);norm['nodes'][0]['extras'].pop('environment110');norm['materials'][74]['normalTexture']['index']=41;self.assertEqual(len(norm['images']),44);self.assertEqual(len(norm['textures']),44);self.assertEqual(len(norm['materials']),76)
            self.assertEqual(norm['images'][:-1],old.doc['images']);self.assertEqual(norm['textures'][:-1],old.doc['textures']);self.assertEqual(norm['bufferViews'][:-1],old.doc['bufferViews']);norm['images'].pop();norm['textures'].pop();norm['bufferViews'].pop();norm['buffers']=copy.deepcopy(old.doc['buffers']);self.assertEqual(norm,old.doc);self.assertEqual(binary(new.path)[:len(binary(old.path))],binary(old.path));self.assertEqual(new.stats['triangles'],old.stats['triangles']);self.assertEqual(new.stats['degenerate_triangles'],0);self.assertTrue(h.audit_tangent_basis(new)['passed'])
            for i,item in enumerate(old.doc['images']):self.assertEqual(bytes(new.view(item['bufferView'])[0]),bytes(old.view(item['bufferView'])[0]))
            for i in range(44):image(new,i)

    def test_locked_sources_acceptedleaf_canonical14_and_stop(self):
        c=self.c
        for k in ('source_delivery','accepted_window','reference'):self.assertEqual(sha(c[k]),c[k+'_sha256'])
        for p,dig in json.loads(Path(c['source_delivery']).read_text())['sources'].items():self.assertEqual(sha(p),dig)
        for row in c['source_models']:self.assertEqual(sha(row['path']),row['sha256'])
        for row in json.loads(Path(c['accepted_window']).read_text())['models']:self.assertEqual(sha(row['path']),row['sha256'])
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),c['STOP_sha256']);can=json.loads((ROOT/'output/soviet-housing-video-exterior/review-64/final-review-64.json').read_text());self.assertEqual(len(can['protected_models']),14)
        for p,dig in can['protected_models'].items():self.assertEqual(sha(p),dig)
        for row in can['records']:self.assertEqual(sha(row['model']),row['model_sha256'])


if __name__=='__main__':
    suite=unittest.TestSuite([GranularNormal110('test_dedicated_normal_binding_no_return104_or_color_change')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(GranularNormal110)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
