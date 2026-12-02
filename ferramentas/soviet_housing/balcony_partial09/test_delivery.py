"""Five-type collection binding, native evidence and protected source checks."""
from pathlib import Path
import hashlib
import json
import unittest
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-partial09'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

class Delivery09(unittest.TestCase):
    def test_old_four_and_shell_are_exact(self):
        claim=json.loads((UNIT/'claim.json').read_text());m=json.loads(Path(claim['prior_assets']).read_text())
        for name,record in m['files'].items():
            self.assertEqual(sha(UNIT/'assets'/name),record['sha256'])
            runtime='secao_simetrica.glb' if name=='shell.glb' else name
            self.assertEqual(sha(UNIT/'inspecao'/runtime),record['sha256'])
        for path,h in claim['protected'].items():self.assertEqual(sha(path),h,path)

    def test_new_model_repeat_and_runtime_exact(self):
        m=json.loads((UNIT/'candidate/manifest.json').read_text())
        for path in ('candidate/open_partial.glb','repeat/open_partial.glb','assets/open_partial.glb','inspecao/open_partial.glb'):
            self.assertEqual(sha(UNIT/path),m['sha256'])
        files=list((UNIT/'assets').glob('*.glb'))
        self.assertEqual(len(files),6)

    def test_current_native_success_and_input_markers(self):
        g=json.loads((UNIT/'captures/generation-validation.json').read_text());n=json.loads((UNIT/'captures/validation.json').read_text());ui=json.loads((UNIT/'ui-validation.json').read_text())
        self.assertTrue(g['passed'] and g['all_five_reachable'] and g['frame_stability'] and g['checks']>0)
        self.assertEqual(len(g['selection']),8)
        self.assertTrue(n['passed'] and n['checks']>0)
        self.assertTrue(ui['passed'] and ui['real_viewport_button_clicks'])
        for path,marker in [('captures/generation.log','BALCONY_GENERATION_RESULT'),('captures/navigation.log','FREE_INSPECTION_RESULT'),('ui.log','VARIANTS_UI_RESULT')]:
            text=(UNIT/path).read_text(errors='replace');self.assertIn(marker,text)
            for bad in ('ERROR:','SCRIPT ERROR','Parse Error'):self.assertNotIn(bad,text)

if __name__=='__main__':unittest.main(verbosity=2)
