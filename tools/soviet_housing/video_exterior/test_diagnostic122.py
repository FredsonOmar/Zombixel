"""122 close-only diagnostic acceptance; full two-view suite remains pending.
No native launches: reads existing GLB/captures and runs Python resource checks.
"""
from pathlib import Path
import hashlib,json,runpy,sys,unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment122';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
base=runpy.run_path(str(Path(__file__).with_name('test_environment122.py')))['PolarityNormal122']


class CloseDiagnostic122(unittest.TestCase):
    def test_actual_close_model_adapter_core_camera_strength_and_image_binding(self):
        p=OUT/'capture-grain/after/manifest.json';m=json.loads(p.read_text());control=json.loads(Path(m['control_manifest']).read_text());model=OUT/'candidate/closed/bloco_baixo_video_envelhecido.glb';self.assertEqual(Path(m['record']['model']).resolve(),model.resolve());self.assertEqual(sha(model),m['record']['model_sha256']);self.assertEqual(sha(m['control_manifest']),m['control_manifest_sha256']);self.assertEqual(sha(m['expanded_core']),m['expanded_core_sha256']);self.assertEqual(sha(Path(__file__).with_name('render_grain122.py')),m['adapter_sha256']);source=Path(m['expanded_core']).read_text();source=source.replace('OUT = Path(%r)'%str(p.parent),'OUT = Path(%r)'%str(Path(control['expanded_core']).parent),1).replace("path = Path(%r) / ('bloco_baixo_' + variant + '.glb')"%str(model.parent),"path = Path(%r) / ('bloco_baixo_' + variant + '.glb')"%str(Path(control['record']['model']).parent),1);self.assertEqual(source,Path(control['expanded_core']).read_text());self.assertEqual(len(m['record']['renders']),1)
        self.assertAlmostEqual(m['effective_imported_normal_strength'][0]['normal_strength'],1.65,delta=1e-6);self.assertIn('polarity122',m['effective_imported_normal_strength'][0]['image_name']);self.assertEqual(m['effective_imported_normal_strength'][0]['color_space'],'Non-Color');self.assertEqual(m['effective_imported_normal_strength'][0]['image_dimensions'],[2048,2048]);self.assertAlmostEqual(m['effective_imported_normal_strength'][1]['normal_strength'],.12,delta=1e-6)
        a,b=m['record']['renders'][0],control['record']['renders'][0];self.assertEqual(a['camera_xyz'],b['camera_xyz']);self.assertEqual(a['target_xyz'],b['target_xyz']);self.assertEqual(sha(a['path']),a['sha256'])
        with Image.open(a['path']) as im:im.load();self.assertEqual(im.size,(1200,900));self.assertGreater(float(np.asarray(im).std()),10)

    def test_saved_normal_control_pixels_independently_reject_wrong_green(self):
        report=json.loads((OUT/'synthetic-controls/control-result.json').read_text());arrays={}
        for row in report['rows']:
            self.assertEqual(sha(row['render']),row['render_sha256'])
            with Image.open(row['render']) as im:im.load();arrays[row['case']]=np.asarray(im.convert('RGB'),dtype=float)/255
        sl=(slice(48,464),slice(48,464));truth=arrays['geometry'][sl];correct=float(np.abs(arrays['normal_flip_green'][sl]-truth).mean());wrong=float(np.abs(arrays['normal_current'][sl]-truth).mean());self.assertLess(correct,.002);self.assertGreater(wrong,.01);self.assertLess(correct,wrong/10)


if __name__=='__main__':
    names=[n for n in unittest.defaultTestLoader.getTestCaseNames(base) if 'reimported_captures' not in n];suite=unittest.TestSuite([*(base(n) for n in names),unittest.defaultTestLoader.loadTestsFromTestCase(CloseDiagnostic122)]);sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
