"""119 lighting-only diagnostic gates, unchanged118artifact and accepted115profile."""
from pathlib import Path
import hashlib,json,runpy,sys,unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment119';RED='--baseline' in sys.argv
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();OLD="    background.inputs['Strength'].default_value = .25";NEW="    background.inputs['Strength'].default_value = .08"


class AmbientFill119(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.c=json.loads((OUT/'claim.json').read_text())

    def test_only_declared_lower_worldstrength_in_actual_core(self):
        for view in ('grain','general'):
            p=OUT.parent/'environment118'/('capture-'+view)/'after/manifest.json' if RED else OUT/('capture-'+view)/'manifest.json';m=json.loads(p.read_text());s=Path(m['expanded_core']).read_text();self.assertEqual(s.count(NEW),1);self.assertNotIn(OLD,s)

    def test_capture_exact_source_except_world_output_effective_state_and_same_model(self):
        for view in ('grain','general'):
            p=OUT/('capture-'+view)/'manifest.json';m=json.loads(p.read_text());control=Path(m['control_manifest']);b=json.loads(control.read_text());self.assertEqual(sha(control),m['control_manifest_sha256']);self.assertEqual(sha(m['expanded_core']),m['expanded_core_sha256']);self.assertEqual(sha(Path(__file__).with_name('render_fill119.py')),m['adapter_sha256']);s=Path(m['expanded_core']).read_text();newout='OUT = Path(%r)'%str(p.parent);oldout='OUT = Path(%r)'%str(Path(b['expanded_core']).parent);self.assertEqual(s.replace(newout,oldout,1).replace(NEW,OLD,1),Path(b['expanded_core']).read_text());self.assertEqual(m['record']['model_sha256'],b['record']['model_sha256']);self.assertEqual(sha(m['record']['model']),m['record']['model_sha256']);g=m['observed_lighting'];self.assertAlmostEqual(g['world_strength'],.08,delta=1e-7);self.assertAlmostEqual(g['sun_energy'],1,delta=1e-7);self.assertAlmostEqual(g['sun_angle'],.20,delta=1e-7);self.assertAlmostEqual(g['exposure'],-.35,delta=1e-6);self.assertEqual(g['sun_color'],[1,1,1]);self.assertEqual(g['samples'],24);self.assertEqual(g['resolution'],[1200,900]);self.assertEqual(g['view_transform'],'AgX');self.assertEqual(g['sky_input'],'ShaderNodeRGBToBW')
            a,bb=m['record']['renders'][0],b['record']['renders'][0];self.assertEqual(a['camera_xyz'],bb['camera_xyz']);self.assertEqual(a['target_xyz'],bb['target_xyz'])

    def test_new_decoded_images_darkening_signal_not_recolored_old_captures(self):
        for view in ('grain','general'):
            m=json.loads((OUT/('capture-'+view)/'manifest.json').read_text());b=json.loads(Path(m['control_manifest']).read_text());arrays=[]
            for row in (b['record']['renders'][0],m['record']['renders'][0]):
                self.assertEqual(sha(row['path']),row['sha256'])
                with Image.open(row['path']) as im:im.load();self.assertEqual(im.size,(1200,900));arrays.append(np.asarray(im.convert('RGB'),dtype=float))
            before,now=arrays;self.assertGreater(float(now.std()),10);self.assertGreater(float(np.mean(np.abs(now-before))),1);self.assertLess(float(now.mean()),float(before.mean()));self.assertGreater(int(np.any(now!=before,axis=2).sum()),10000)

    def test_sources_models_accepted115_canonical14_STOP_unchanged_no_new_model(self):
        c=self.c
        for k in ('source_delivery','accepted_sill','reference'):self.assertEqual(sha(c[k]),c[k+'_sha256'])
        for p,v in json.loads(Path(c['source_delivery']).read_text())['sources'].items():self.assertEqual(sha(p),v)
        for row in c['source_models']:self.assertEqual(sha(row['path']),row['sha256'])
        for row in json.loads(Path(c['accepted_sill']).read_text())['models_preserved']:self.assertEqual(sha(row['path']),row['sha256'])
        for folder in ('candidate','rebuild','rebuild-one','rebuild-two'):self.assertFalse((OUT/folder).exists())
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),c['STOP_sha256']);can=json.loads((ROOT/'output/soviet-housing-video-exterior/review-64/final-review-64.json').read_text())
        for p,v in can['protected_models'].items():self.assertEqual(sha(p),v)
        for row in can['records']:self.assertEqual(sha(row['model']),row['model_sha256'])


if __name__=='__main__':
    suite=unittest.TestSuite([AmbientFill119('test_only_declared_lower_worldstrength_in_actual_core')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(AmbientFill119)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
