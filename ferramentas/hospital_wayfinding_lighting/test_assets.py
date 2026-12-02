"""Resource and isolated-viewer infrastructure checks, not game acceptance."""
from pathlib import Path
import hashlib
import importlib.util
import json
import sys
import unittest
from unittest.mock import patch
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
TOOL = Path(__file__).parent
OUT = ROOT / 'output/hospital-wayfinding-lighting'
ASSETS = ROOT / 'assets/environment_3d/hospital_wayfinding_lighting'


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class ViewerInfrastructureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.review = load('wayfinding_review_infra', TOOL / 'review.py')

    def test_transient_permission_retries(self):
        with patch.object(self.review, '_atomic_write', side_effect=[PermissionError(), None]) as writer, patch.object(self.review.time, 'sleep'):
            self.review.atomic_write(Path('unused'), b'fixture')
            self.assertEqual(writer.call_count, 2)

    def test_permanent_permission_propagates(self):
        with patch.object(self.review, '_atomic_write', side_effect=PermissionError()) as writer, patch.object(self.review.time, 'sleep'):
            with self.assertRaises(PermissionError):
                self.review.atomic_write(Path('unused'), b'fixture')
            self.assertEqual(writer.call_count, 6)

    def test_other_errors_do_not_retry(self):
        with patch.object(self.review, '_atomic_write', side_effect=OSError('unrelated')) as writer:
            with self.assertRaises(OSError):
                self.review.atomic_write(Path('unused'), b'fixture')
            self.assertEqual(writer.call_count, 1)


class ResourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scope = json.loads((TOOL / 'manifest.json').read_text(encoding='utf-8'))
        cls.expected = [i['id'] + '__' + s for i in cls.scope['items'] for s in i['states']]
        cls.audit_module = load('wayfinding_resource_audit', ROOT / 'ferramentas/fuel_station/validate.py')
        cls.tangent_module = load('wayfinding_resource_tangent', ROOT / 'ferramentas/structure_completion_batch/tangent_check.py')
        cls.audits = {}
        for slug in cls.expected:
            audit = cls.audit_module.Audit(ASSETS / (slug + '.glb'))
            result = audit.run()
            cls.audits[slug] = (audit, result)

    def test_manifest_and_actual_inventory(self):
        self.assertEqual(len(self.scope['items']), 7)
        self.assertEqual(len(self.expected), 15)
        self.assertEqual({p.stem for p in ASSETS.glob('*.glb')}, set(self.expected))
        for slug in self.expected:
            meta = json.loads((ASSETS / (slug + '.asset.json')).read_text(encoding='utf-8'))
            self.assertEqual(meta['sha256'], sha(ASSETS / (slug + '.glb')))
            self.assertEqual(meta['meshes'], self.audits[slug][1]['statistics']['meshes'])
            self.assertEqual(meta['triangles'], self.audits[slug][1]['statistics']['triangles'])

    def test_all_attributes_and_derivative_tangents(self):
        for slug, (audit, result) in self.audits.items():
            self.assertEqual(result['errors'], [], slug)
            self.assertEqual(result['warnings'], [], slug)
            self.assertEqual(result['statistics']['degenerate_triangles'], 0, slug)
            tangent = self.tangent_module.audit_tangent_basis(audit)
            self.assertTrue(tangent['passed'], (slug, tangent))

    def test_embedded_images_and_material_provenance(self):
        for slug, (audit, result) in self.audits.items():
            self.assertEqual(result['statistics']['images'], result['statistics']['decoded_images'])
            self.assertTrue(all('uri' not in im for im in audit.doc.get('images', [])), slug)
            meta = json.loads((ASSETS / (slug + '.asset.json')).read_text(encoding='utf-8'))
            for source in meta['sources']:
                p = ROOT / source['path']
                self.assertEqual(sha(p), source['sha256'], str(p))
                if p.suffix.lower() in ('.png', '.jpg', '.jpeg'):
                    with Image.open(p) as im:
                        im.load()

    def test_broken_fixtures_change_geometry_not_only_materials(self):
        def signature(audit):
            payload = []
            for mesh in audit.doc['meshes']:
                for primitive in mesh['primitives']:
                    payload.append(audit.accessor(primitive['attributes']['POSITION'])[1])
                    if 'indices' in primitive:
                        payload.append(audit.accessor(primitive['indices'])[1])
            return hashlib.sha256(json.dumps(payload).encode()).hexdigest()
        for ident in ('ceiling_fixture', 'wall_fixture'):
            self.assertNotEqual(signature(self.audits[ident + '__intact_off'][0]), signature(self.audits[ident + '__broken_off'][0]))

    def test_no_game_lights_or_animations(self):
        for slug, (audit, _) in self.audits.items():
            self.assertFalse(audit.doc.get('animations'), slug)
            self.assertNotIn('KHR_lights_punctual', audit.doc.get('extensions', {}), slug)

    def test_render_hashes_decoding_and_coverage(self):
        rows = json.loads((OUT / 'render-manifest.json').read_text(encoding='utf-8'))['images']
        self.assertEqual(len(rows), len(self.expected))
        self.assertEqual({r['slug'] for r in rows}, set(self.expected))
        for row in rows:
            path = ROOT / row['file']
            self.assertEqual(sha(path), row['sha256'])
            self.assertEqual(sha(ASSETS / (row['slug'] + '.glb')), row['model_sha256'])
            with Image.open(path) as im:
                im.load()
                self.assertEqual(im.size, (1100, 850))

    def test_real_viewer_all_states_and_cleanup(self):
        report = json.loads((OUT / 'viewer/browser-validation.json').read_text(encoding='utf-8'))
        self.assertEqual(report['models'], self.expected)
        self.assertTrue(report['orbit'] and report['zoom'] and report['complete_model_framing'])
        self.assertEqual(report['render_errors'], [])
        self.assertEqual([r['mode'] for r in report['results']], ['close', 'crash', 'unchanged-reopen'])
        for row in report['results']:
            self.assertTrue(row['listener_closed'] and row['supervisor_closed'] and row['browser_closed'])
            self.assertEqual(row['sha256'], {s: sha(ASSETS / (s + '.glb')) for s in self.expected})

    def test_previously_delivered_and_gameplay_preserved(self):
        rows = json.loads((OUT / 'protected-baseline.json').read_text(encoding='utf-8'))
        for path, digest in rows.items():
            self.assertEqual(sha(ROOT / path), digest, path)


if __name__ == '__main__':
    unittest.main(verbosity=2)
