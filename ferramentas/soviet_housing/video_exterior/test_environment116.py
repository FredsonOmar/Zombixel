"""116 exact JSON-field/BIN preservation and scoped normal-strength checks."""
from pathlib import Path
from unittest.mock import patch
import copy,hashlib,json,runpy,sys,unittest
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment116';RED='--baseline' in sys.argv
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:g=runpy.run_path(str(Path(__file__).with_name('test_panel96.py')))
finally:sys.argv=saved
h=g['h'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def binary(p):
    b=p.read_bytes();n=int.from_bytes(b[12:16],'little');return b[28+n:]


class PlasterStrength116(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=json.loads((OUT/'claim.json').read_text());cls.items=[]
        for row in cls.c['source_models']:
            old=h.Audit(Path(row['path']));new=h.Audit(Path(row['path']) if RED else OUT/'candidate'/row['case']/Path(row['path']).name)
            for a in (old,new):assert not a.run()['errors']
            cls.items.append((old,new))

    def test_normal_scale_scoped_to_front_plaster_not_returns_or_window(self):
        for old,new in self.items:
            self.assertEqual(old.doc['materials'][74]['normalTexture'],{'index':43,'texCoord':0,'scale':1.0});self.assertEqual(new.doc['materials'][74]['normalTexture'],{'index':43,'texCoord':0,'scale':1.65});self.assertEqual([(i,j,new.doc['accessors'][p['indices']]['count']//3) for i,m in enumerate(new.doc['meshes']) for j,p in enumerate(m['primitives']) if p.get('material')==74],[(1,1,752)]);self.assertEqual(new.doc['materials'][75]['normalTexture'],old.doc['materials'][75]['normalTexture']);self.assertEqual(new.doc['materials'][42],old.doc['materials'][42])

    def test_whole_geometry_attributes_images_albedo_roughness_exact115(self):
        for old,new in self.items:
            norm=copy.deepcopy(new.doc);norm['materials'][74]['normalTexture']['scale']=1.0;norm['nodes'][0]['extras'].pop('environment116');self.assertEqual(norm,old.doc);self.assertEqual(binary(new.path),binary(old.path));self.assertEqual(new.stats,old.stats);self.assertTrue(h.audit_tangent_basis(new)['passed']);self.assertEqual(new.doc['meshes'][136],old.doc['meshes'][136]);self.assertEqual(len(new.doc['images']),44)

    def test_three_reimported_capture_models_lighting_controls_and_effective_normals(self):
        before=next(r for r in self.c['source_models'] if r['case']=='closed')
        for view,case in (('general','after'),('grain','before'),('grain','after')):
            p=OUT/('capture-'+view)/case/'manifest.json';m=json.loads(p.read_text());control=json.loads(Path(m['control_manifest']).read_text());model=Path(before['path']) if case=='before' else OUT/'candidate/closed'/Path(before['path']).name;self.assertEqual(Path(m['record']['model']).resolve(),model.resolve());self.assertEqual(sha(model),m['record']['model_sha256']);self.assertEqual(sha(m['control_manifest']),m['control_manifest_sha256']);self.assertEqual(sha(m['expanded_core']),m['expanded_core_sha256']);self.assertEqual(sha(Path(__file__).with_name('render_grain116.py')),m['adapter_sha256']);s=Path(m['expanded_core']).read_text();s=s.replace('OUT = Path(%r)'%str(p.parent),'OUT = Path(%r)'%str(Path(control['expanded_core']).parent),1).replace("path = Path(%r) / ('bloco_baixo_' + variant + '.glb')"%str(model.parent),"path = Path(%r) / ('bloco_baixo_' + variant + '.glb')"%str(Path(control['record']['model']).parent),1);self.assertEqual(s,Path(control['expanded_core']).read_text());probes=m['effective_imported_normal_strength'];self.assertEqual(len(probes),2);self.assertAlmostEqual(probes[0]['normal_strength'],1.65 if case=='after' else 1.0,delta=1e-6);self.assertEqual(probes[0]['image_dimensions'],[2048,2048]);self.assertAlmostEqual(probes[1]['normal_strength'],.12,delta=1e-6)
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
        mod=runpy.run_path(str(Path(__file__).with_name('build_environment116.py')));real=Path.read_text;fake=copy.deepcopy(c);target=OUT/'guard-no-write'
        def read(p,*a,**k):return json.dumps(fake) if p.resolve()==(OUT/'claim.json').resolve() else real(p,*a,**k)
        for missing in (None,*c['recipe_dependencies']):
            fake['recipe_dependencies']={} if missing is None else {p:v for p,v in c['recipe_dependencies'].items() if p!=missing}
            with patch.object(Path,'read_text',read),patch.dict('os.environ',{'ENVIRONMENT116_OUT':str(target)}):
                with self.assertRaisesRegex(AssertionError,'Missing recipe dependencies'):mod['main']()
            self.assertFalse(target.exists())


if __name__=='__main__':
    suite=unittest.TestSuite([PlasterStrength116('test_normal_scale_scoped_to_front_plaster_not_returns_or_window')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(PlasterStrength116)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
