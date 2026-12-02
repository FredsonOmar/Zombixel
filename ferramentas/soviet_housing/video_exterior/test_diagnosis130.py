"""130 diagnostic QA: image provenance/crops, render controls and preservation only."""
from pathlib import Path
import ast,hashlib,json,sys,unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment130'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();RED='--baseline' in sys.argv


def settings(path):
    values={}
    for node in ast.walk(ast.parse(Path(path).read_text())):
        if isinstance(node,ast.Assign):
            for target in node.targets:
                key=ast.unparse(target)
                if key in ('scene.cycles.samples','scene.cycles.use_denoising'):values[key]=ast.literal_eval(node.value)
    return values


class Diagnosis130(unittest.TestCase):
    def test_denoising_off_contract_is_sensitive_to_old_enabled_control(self):
        p=OUT.parent/'environment129/capture-candidate129/expanded-render.py' if RED else OUT/'capture-quality130_raw32/expanded-render.py'
        self.assertIs(settings(p)['scene.cycles.use_denoising'],False)

    def test_existing_model_and_actual_capture_presentation(self):
        c=json.loads((OUT/'render-diagnostic-claim.json').read_text());control=json.loads(Path(c['control_render_manifest']).read_text())
        captures=[]
        for name,count,script in [('quality130_raw32',32,'render_quality130.py'),('quality130_raw128',128,'render_quality130_convergence.py')]:
            folder=OUT/('capture-'+name);m=json.loads((folder/'manifest.json').read_text());s=settings(folder/'expanded-render.py')
            self.assertEqual(s,{'scene.cycles.samples':count,'scene.cycles.use_denoising':False});self.assertEqual(m['scene']['samples'],count)
            expected=dict(control['scene']);expected['samples']=count;self.assertEqual(m['scene'],expected)
            for key in ('model_sha256','normal_image','normal_strength'):self.assertEqual(m[key],control[key])
            self.assertEqual(sha(m['model']),m['model_sha256']);self.assertEqual(sha(m['render']),m['render_sha256']);self.assertEqual(sha(Path(__file__).with_name(script)),m['adapter_sha256'])
            with Image.open(m['render']) as im:im.load();self.assertEqual(im.size,(1000,1000));self.assertGreater(float(np.asarray(im).std()),10)
            captures.append(m)
        self.assertNotEqual(captures[0]['render_sha256'],control['render_sha256'])
        a=(OUT/'capture-quality130_raw32/expanded-render.py').read_text();b=(OUT/'capture-quality130_raw128/expanded-render.py').read_text()
        self.assertEqual(b.replace("case='quality130_raw128'","case='quality130_raw32'",1).replace('scene.cycles.samples=128','scene.cycles.samples=32',1),a)

    def test_native_crops_are_exact_and_display_is_not_physical_calibration(self):
        m=json.loads((OUT/'diagnostic/manifest.json').read_text());self.assertFalse(m['new_model_generated']);self.assertFalse(m['physical_scale_or_camera_match_claimed'])
        for row in m['regions']:
            self.assertEqual(sha(row['source']),row['source_sha256']);self.assertEqual(sha(row['native']),row['native_sha256'])
            with Image.open(row['source']) as source,Image.open(row['native']) as native:
                source.load();native.load();expected=source.convert('RGB').crop(row['crop']);self.assertTrue(np.array_equal(np.asarray(expected),np.asarray(native)));self.assertEqual(native.size,tuple(row['native_size']))
            a,b,c,d=row['crop'];e,f,g,h=row['observation_box'];self.assertTrue(a<=e<g<=c and b<=f<h<=d)
        self.assertEqual(sha(m['board']),m['board_sha256'])
        with Image.open(m['board']) as im:im.load();self.assertEqual(im.size,(1200,820))
        boards=json.loads((OUT/'boards130.json').read_text())
        for row in boards['boards']:
            self.assertEqual(sha(row['path']),row['sha256'])
            with Image.open(row['path']) as im:im.load();self.assertEqual(im.size,tuple(row['dimensions']))
            for item in row['inputs']:self.assertEqual(sha(item['path']),item['sha256'])

    def test_frozen_sources_and_protected_models_STOP_unchanged(self):
        for name in ('claim.json','render-diagnostic-claim.json','convergence-claim.json'):
            c=json.loads((OUT/name).read_text())
            for p,v in c['frozen_inputs'].items():self.assertEqual(sha(p),v,p)
        c=json.loads((OUT/'claim.json').read_text());d=json.loads(Path(c['source_trial']).read_text())
        for row in d['models']:self.assertEqual(sha(row['path']),row['sha256'])
        c127=json.loads((OUT.parent/'environment127/claim.json').read_text())
        for receipt in (c127['baseline_delivery'],c127['latest_trial']):
            for row in json.loads(Path(receipt).read_text())['models']:self.assertEqual(sha(row['path']),row['sha256'])
        for row in json.loads(Path(c127['variation120']).read_text())['models_preserved']:self.assertEqual(sha(row['path']),row['sha256'])
        final=json.loads((ROOT/'output/soviet-housing-video-exterior/review-64/final-review-64.json').read_text())
        for p,v in final['protected_models'].items():self.assertEqual(sha(p),v)
        for row in final['records']:self.assertEqual(sha(row['model']),row['model_sha256'])
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),d['preservation']['STOP_sha256'])


if __name__=='__main__':
    names=['test_denoising_off_contract_is_sensitive_to_old_enabled_control'] if RED else unittest.defaultTestLoader.getTestCaseNames(Diagnosis130)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(Diagnosis130(n) for n in names)).wasSuccessful())
