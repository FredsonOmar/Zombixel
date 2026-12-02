"""117 normal-only density, independent resource gates; recipe oracle disclosed."""
from pathlib import Path
from unittest.mock import patch
import copy,hashlib,io,json,runpy,sys,unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment117';RED='--baseline' in sys.argv
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:g=runpy.run_path(str(Path(__file__).with_name('test_panel96.py')))
finally:sys.argv=saved
h=g['h'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def image(a,i):
    im=Image.open(io.BytesIO(bytes(a.view(a.doc['images'][i]['bufferView'])[0])));im.load();return im


def binary(p):
    b=p.read_bytes();n=int.from_bytes(b[12:16],'little');return b[28+n:]


class DenseNormal117(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=json.loads((OUT/'claim.json').read_text());cls.items=[]
        for row in cls.c['source_models']:
            old=h.Audit(Path(row['path']));new=h.Audit(Path(row['path']) if RED else OUT/'candidate'/row['case']/Path(row['path']).name)
            for a in (old,new):assert not a.run()['errors']
            cls.items.append((old,new))

    def test_only_front_normal_new_binding_strength_not_increased(self):
        for old,new in self.items:
            self.assertEqual(old.doc['materials'][74]['normalTexture'],{'index':43,'texCoord':0,'scale':1.65});self.assertEqual(new.doc['materials'][74]['normalTexture'],{'index':44,'texCoord':0,'scale':1.65});self.assertEqual(new.doc['textures'][44],{'name':'first_window_density117_authored_normal','source':44,'sampler':8});self.assertEqual([(i,j,new.doc['accessors'][p['indices']]['count']//3) for i,m in enumerate(new.doc['meshes']) for j,p in enumerate(m['primitives']) if p.get('material')==74],[(1,1,752)])

    def test_normal_quality_periodicity_density_and_recipe_not_reference_truth(self):
        recipe=runpy.run_path(str(Path(__file__).with_name('surface_environment117.py')));base,dense=recipe['fields']();self.assertTrue((dense>=base).all());changed=float(np.mean(dense>base+1e-7));self.assertGreater(changed,.20);self.assertLess(changed,.70);coverage0=float(np.mean(base>.0005));coverage1=float(np.mean(dense>.0005));self.assertGreater(coverage1-coverage0,.15);self.assertLess(coverage1,.80);expected=np.asarray(recipe['normal_grain']())
        for old,new in self.items:
            im=image(new,44);self.assertEqual(im.size,(2048,2048));self.assertEqual(im.mode,'RGB');a=np.asarray(im).astype(float);n=a/127.5-1;self.assertLess(float(np.abs(np.linalg.norm(n,axis=2)-1).max()),.015);self.assertGreater(float(n[:,:,2].min()),.4);self.assertLess(float(np.max(np.abs(n[:,:,:2].mean(axis=(0,1))))),.01);self.assertTrue(np.array_equal(expected,np.asarray(im)));self.assertFalse(np.array_equal(np.asarray(image(old,43)),np.asarray(im)));jump=np.abs(a[:,0,:2]-a[:,-1,:2]).mean()+np.abs(a[0,:,:2]-a[-1,:,:2]).mean();internal=np.abs(a[:,:,:2]-np.roll(a[:,:,:2],1,axis=1)).mean()+np.abs(a[:,:,:2]-np.roll(a[:,:,:2],1,axis=0)).mean();self.assertLess(float(jump),float(internal)*1.30)

    def test_whole_geometry_attributes_albedo_roughness_and_all_old_images_exact116(self):
        for old,new in self.items:
            norm=copy.deepcopy(new.doc);norm['materials'][74]['normalTexture']['index']=43;norm['nodes'][0]['extras'].pop('environment117');self.assertEqual(norm['images'][:-1],old.doc['images']);self.assertEqual(norm['textures'][:-1],old.doc['textures']);self.assertEqual(norm['bufferViews'][:-1],old.doc['bufferViews']);norm['images'].pop();norm['textures'].pop();norm['bufferViews'].pop();norm['buffers']=copy.deepcopy(old.doc['buffers']);self.assertEqual(norm,old.doc);self.assertEqual(binary(new.path)[:len(binary(old.path))],binary(old.path));self.assertEqual(new.doc['meshes'][136],old.doc['meshes'][136]);self.assertEqual(new.stats['triangles'],old.stats['triangles']);self.assertEqual(new.stats['degenerate_triangles'],0);self.assertTrue(h.audit_tangent_basis(new)['passed'])
            for i,im in enumerate(old.doc['images']):self.assertEqual(bytes(new.view(im['bufferView'])[0]),bytes(old.view(im['bufferView'])[0]));image(new,i)

    def test_two_reimported_captures_frozen116_controls_and_new_normal_image(self):
        model=OUT/'candidate/closed'/Path(self.c['source_models'][0]['path']).name
        for view in ('general','grain'):
            p=OUT/('capture-'+view)/'after/manifest.json';m=json.loads(p.read_text());control=json.loads(Path(m['control_manifest']).read_text());self.assertEqual(Path(m['record']['model']).resolve(),model.resolve());self.assertEqual(sha(model),m['record']['model_sha256']);self.assertEqual(sha(m['control_manifest']),m['control_manifest_sha256']);self.assertEqual(sha(m['expanded_core']),m['expanded_core_sha256']);self.assertEqual(sha(Path(__file__).with_name('render_grain117.py')),m['adapter_sha256']);s=Path(m['expanded_core']).read_text();s=s.replace('OUT = Path(%r)'%str(p.parent),'OUT = Path(%r)'%str(Path(control['expanded_core']).parent),1).replace("path = Path(%r) / ('bloco_baixo_' + variant + '.glb')"%str(model.parent),"path = Path(%r) / ('bloco_baixo_' + variant + '.glb')"%str(Path(control['record']['model']).parent),1);self.assertEqual(s,Path(control['expanded_core']).read_text());probes=m['effective_imported_normal_strength'];self.assertEqual(len(probes),2);self.assertAlmostEqual(probes[0]['normal_strength'],1.65,delta=1e-6);self.assertEqual(probes[0]['image_dimensions'],[2048,2048]);self.assertIn('density117',probes[0]['image_name']);self.assertAlmostEqual(probes[1]['normal_strength'],.12,delta=1e-6)
            for row in m['record']['renders']:self.assertEqual(sha(row['path']),row['sha256'])

    def test_approval115_sources_canonical14_STOP_and_recipe_guards(self):
        c=self.c
        for k in ('source_delivery','accepted_sill','reference'):self.assertEqual(sha(c[k]),c[k+'_sha256'])
        for row in c['source_models']:self.assertEqual(sha(row['path']),row['sha256'])
        for p,v in json.loads(Path(c['source_delivery']).read_text())['sources'].items():self.assertEqual(sha(p),v)
        for p,v in c['recipe_dependencies'].items():self.assertEqual(sha(p),v)
        for row in json.loads(Path(c['accepted_sill']).read_text())['models_preserved']:self.assertEqual(sha(row['path']),row['sha256'])
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),c['STOP_sha256']);can=json.loads((ROOT/'output/soviet-housing-video-exterior/review-64/final-review-64.json').read_text())
        for p,v in can['protected_models'].items():self.assertEqual(sha(p),v)
        for row in can['records']:self.assertEqual(sha(row['model']),row['model_sha256'])
        mod=runpy.run_path(str(Path(__file__).with_name('build_environment117.py')));real=Path.read_text;fake=copy.deepcopy(c);target=OUT/'guard-no-write'
        def read(p,*a,**k):return json.dumps(fake) if p.resolve()==(OUT/'claim.json').resolve() else real(p,*a,**k)
        for missing in (None,*c['recipe_dependencies']):
            fake['recipe_dependencies']={} if missing is None else {p:v for p,v in c['recipe_dependencies'].items() if p!=missing}
            with patch.object(Path,'read_text',read),patch.dict('os.environ',{'ENVIRONMENT117_OUT':str(target)}):
                with self.assertRaisesRegex(AssertionError,'Missing recipe dependencies'):mod['main']()
            self.assertFalse(target.exists())


if __name__=='__main__':
    suite=unittest.TestSuite([DenseNormal117('test_only_front_normal_new_binding_strength_not_increased')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(DenseNormal117)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
