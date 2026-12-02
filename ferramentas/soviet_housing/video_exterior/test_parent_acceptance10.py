"""Parent acceptance: current artifacts and bounded preservation versus review09."""
from collections import Counter
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import re
import unittest
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'output/soviet-housing-video-exterior/review-10'
BASE = OUT / 'baseline-review09'
spec = importlib.util.spec_from_file_location('parent10_helpers', Path(__file__).with_name('test_video.py'))
h = importlib.util.module_from_spec(spec)
spec.loader.exec_module(h)

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

class ParentAcceptance10(unittest.TestCase):
    def test_current_artifact_render_and_rebuild_receipts(self):
        staging = json.loads((OUT / 'final-review-10-staging.json').read_text())
        for group in ('models', 'renders', 'boards'):
            for row in staging[group]:
                self.assertEqual(sha(ROOT / row['path']), row['sha256'])
                if group != 'models':
                    with Image.open(ROOT / row['path']) as im:
                        im.load()
                        self.assertEqual(list(im.size), row['size'])
        current = json.loads((OUT / 'final/manifest.json').read_text())
        prior = json.loads((BASE / 'output/soviet-housing-video-exterior/review-09/final/manifest.json').read_text())
        self.assertEqual(len(current['records']), 2)
        for row in current['records']:
            self.assertEqual(sha(row['model']), row['model_sha256'])
            previous = next(x for x in prior['records'] if x['variant'] == row['variant'])
            self.assertEqual({v['view'] for v in row['renders']}, {'full', 'roof', 'entrada', 'sacadas', 'hero_vertical'})
            for view in row['renders']:
                self.assertEqual(sha(view['path']), view['sha256'])
                old = next(x for x in previous['renders'] if x['view'] == view['view'])
                for key in ('camera_xyz', 'target_xyz', 'lens_mm'):
                    self.assertEqual(view[key], old[key])
        det = json.loads((OUT / 'parent-determinism10.json').read_text())
        self.assertTrue(det['fresh_process'] and det['identical'])
        self.assertEqual(det['exit_code'], 0)
        for row in det['models']:
            self.assertEqual(sha(row['candidate']), row['sha256'])
            self.assertEqual(sha(row['rebuilt']), row['sha256'])
        for path, expected in det['source_hashes'].items():
            self.assertEqual(sha(ROOT / path), expected)
        for name, expected in (('parent-tests10.log', 14), ('parent-scope-green.log', 3)):
            text = (OUT / name).read_text()
            self.assertEqual(int(re.search(r'Ran (\d+) tests', text).group(1)), expected)
            self.assertTrue(text.rstrip().endswith('OK'))

    def test_owner_snapshots_and_protected_files(self):
        owner = 'soviet-housing-conversation-video-exterior'
        for path in (OUT / 'production-claim.json', OUT.parent / 'production-claim.json'):
            self.assertEqual(json.loads(path.read_text())['owner'], owner)
        snapshot = json.loads((BASE / 'snapshot.json').read_text())
        self.assertEqual(len(snapshot), 59)
        allowed = {'ferramentas/soviet_housing/video_exterior/build.py', 'ferramentas/soviet_housing/video_exterior/macro_fields.py'}
        for relative, row in snapshot.items():
            self.assertEqual(sha(row['snapshot']), row['sha256'])
            if relative not in allowed:
                self.assertEqual(sha(ROOT / relative), row['sha256'], relative)
        protected = json.loads((OUT.parent / 'protected-before.json').read_text())
        self.assertEqual(len(protected), 14)
        for path, expected in protected.items():
            self.assertEqual(sha(path), expected)

    def test_materials_and_twenty_nine_embedded_images_preserved(self):
        for condition in ('conservado', 'envelhecido'):
            name = 'bloco_baixo_video_' + condition + '.glb'
            a = h.Audit(OUT / 'candidate' / name)
            b = h.Audit(BASE / 'assets/environment_3d/soviet_housing' / name)
            self.assertEqual(a.run()['errors'], [])
            self.assertEqual(b.run()['errors'], [])
            self.assertEqual(a.doc['materials'], b.doc['materials'])
            old = [hashlib.sha256(bytes(b.view(im['bufferView'])[0])).hexdigest() for im in b.doc['images']]
            now = [hashlib.sha256(bytes(a.view(im['bufferView'])[0])).hexdigest() for im in a.doc['images']]
            self.assertEqual(len(now), 30)
            changed = [i for i, pair in enumerate(zip(old, now)) if pair[0] != pair[1]]
            wall = next(m for m in a.doc['materials'] if m['name'] == 'exposed_aggregate_facade')
            texture = wall['pbrMetallicRoughness']['baseColorTexture']['index']
            self.assertEqual(changed, [a.doc['textures'][texture]['source']])

    def test_geometry_outside_two_flanking_strips_preserved(self):
        def unaffected(a, rounded):
            result = Counter()
            for mesh in a.doc['meshes']:
                for tri in h.geometry(a, {mesh['name']}):
                    edited = all(4.0 <= p[2] <= 5.01 and .54 <= p[1] <= 14.061 and (2.999 <= p[0] <= 6.001 or 8.999 <= p[0] <= 12.001) for p in tri)
                    if not edited:
                        coords = tuple(tuple(round(v, 7) for v in p) for p in tri) if rounded else tri
                        result[(mesh['name'], coords)] += 1
            return result
        for condition in ('conservado', 'envelhecido'):
            name = 'bloco_baixo_video_' + condition + '.glb'
            a = h.Audit(OUT / 'candidate' / name)
            b = h.Audit(BASE / 'assets/environment_3d/soviet_housing' / name)
            a.run()
            b.run()
            self.assertEqual(unaffected(a, True), unaffected(b, True), condition)
            for material in ('primary_entrance_brown_leaf', 'blue_green_entrance_metal', 'roof_membrane', 'roof_service_render', 'reference_balcony_blue_panels', 'reference_balcony_white_cladding'):
                self.assertEqual(h.shape(a, material), h.shape(b, material), material)
            before, after = unaffected(b, False), unaffected(a, False)
            print('PRESERVATION', condition, 'outside exact added/removed', sum((after-before).values()), sum((before-after).values()), '; rounded to 7 decimal places equal; not byte-identical geometry', flush=True)

if __name__ == '__main__':
    unittest.main(verbosity=2)
