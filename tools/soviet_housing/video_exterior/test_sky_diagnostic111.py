"""111 presentation diagnostic acceptance, not asset approval/material calibration."""
from pathlib import Path
import copy,hashlib,json,runpy,sys,unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment111';RED='--baseline' in sys.argv
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
OLD="    scene.world.node_tree.links.new(sky.outputs['Color'],background.inputs['Color'])"
NEW="    sky_bw=scene.world.node_tree.nodes.new('ShaderNodeRGBToBW')\n    scene.world.node_tree.links.new(sky.outputs['Color'],sky_bw.inputs[0])\n    scene.world.node_tree.links.new(sky_bw.outputs[0],background.inputs['Color'])"


class SkyDiagnostic111(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.c=json.loads((OUT/'claim.json').read_text())

    def test_required_sky_only_diagnostic_observed_graph(self):
        p=OUT.parent/'environment110/captures-side/after/manifest.json' if RED else OUT/'capture-grain/manifest.json';m=json.loads(p.read_text());g=m.get('observed_world_graph',{});self.assertEqual(g.get('path'),['ShaderNodeTexSky','ShaderNodeRGBToBW','ShaderNodeBackground'])
        self.assertAlmostEqual(g['world_strength'],.25,delta=1e-7);self.assertAlmostEqual(g['sun_energy'],1.0,delta=1e-7);self.assertAlmostEqual(g['sun_angle'],.20,delta=1e-7);self.assertAlmostEqual(g['exposure'],-.35,delta=1e-6);self.assertEqual(g['sun_color'],[1,1,1]);self.assertEqual(g['view_transform'],'AgX');self.assertEqual(g['samples'],24);self.assertEqual(g['resolution'],[1200,900])

    def test_actual_expanded_renderer_only_allowed_sky_block_and_owned_output(self):
        for view in ('general','grain'):
            m=json.loads((OUT/('capture-'+view)/'manifest.json').read_text());proof=m['allowed_difference_proof'];self.assertEqual(sha(proof['expanded_core']),proof['expanded_core_sha256']);self.assertEqual(sha(proof['control_adapter']),proof['control_adapter_sha256']);self.assertEqual(sha(Path(__file__).with_name('render_sky_diagnostic111.py')),m['sky_diagnostic111_adapter_sha256']);text=Path(proof['expanded_core']).read_text();self.assertEqual(text.count(NEW),1);rest=text.replace(NEW,OLD,1);self.assertEqual(hashlib.sha256(rest.encode('utf-8')).hexdigest(),proof['control_core_after_output_normalization_sha256']);self.assertTrue(proof['exact_except_sky_chroma_and_owned_output_path']);self.assertTrue(proof['verified_before_render']);self.assertIn(str(OUT/('capture-'+view)),str(Path(proof['expanded_core'])))
            bpath=OUT.parent/'environment110'/('capture/manifest.json' if view=='general' else 'captures-side/after/manifest.json');b=json.loads(bpath.read_text());self.assertEqual(m['record']['model_sha256'],b['record']['model_sha256']);a=m['record']['renders'];bb=b['record']['renders'];self.assertEqual({r['view'] for r in a},{r['view'] for r in bb});self.assertEqual(len(a),1)
            for row in a:
                before=next(r for r in bb if r['view']==row['view']);self.assertEqual(row['camera_xyz'],before['camera_xyz']);self.assertEqual(row['target_xyz'],before['target_xyz'])

    def test_decoded_captures_have_real_changed_display_signal_not_postprocessed_baseline(self):
        for view in ('general','grain'):
            m=json.loads((OUT/('capture-'+view)/'manifest.json').read_text());b=json.loads((OUT.parent/'environment110'/('capture/manifest.json' if view=='general' else 'captures-side/after/manifest.json')).read_text());a=m['record']['renders'][0];bb=b['record']['renders'][0];self.assertEqual(sha(a['path']),a['sha256']);self.assertEqual(sha(bb['path']),bb['sha256'])
            with Image.open(a['path']) as im:im.load();self.assertEqual(im.size,(1200,900));now=np.asarray(im.convert('RGB'),dtype=float)
            with Image.open(bb['path']) as im:im.load();self.assertEqual(im.size,(1200,900));before=np.asarray(im.convert('RGB'),dtype=float)
            self.assertGreater(float(np.std(now)),10);self.assertGreater(float(np.mean(np.abs(now-before))),1);self.assertGreater(int(np.any(now!=before,axis=2).sum()),10000)

    def test_every_model_source_acceptedwindow_canonical14_and_stop_unchanged(self):
        c=self.c
        for k in ('source_delivery','accepted_window','reference'):self.assertEqual(sha(c[k]),c[k+'_sha256'])
        for p,dig in json.loads(Path(c['source_delivery']).read_text())['sources'].items():self.assertEqual(sha(p),dig)
        self.assertFalse((OUT/'candidate').exists());self.assertFalse((OUT/'rebuild').exists())
        for row in c['source_models']:self.assertEqual(sha(row['path']),row['sha256']);self.assertEqual(sha(row['rebuilt']),row['sha256'])
        for row in json.loads(Path(c['accepted_window']).read_text())['models']:self.assertEqual(sha(row['path']),row['sha256'])
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),c['STOP_sha256']);can=json.loads((ROOT/'output/soviet-housing-video-exterior/review-64/final-review-64.json').read_text());self.assertEqual(len(can['protected_models']),14)
        for p,dig in can['protected_models'].items():self.assertEqual(sha(p),dig)
        for row in can['records']:self.assertEqual(sha(row['model']),row['model_sha256'])


if __name__=='__main__':
    suite=unittest.TestSuite([SkyDiagnostic111('test_required_sky_only_diagnostic_observed_graph')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(SkyDiagnostic111)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
