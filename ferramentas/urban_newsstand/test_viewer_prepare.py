"""Adapter contracts exercised with isolated fixture bytes, not a model render."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import review


class PrepareTests(unittest.TestCase):
    def test_missing_asset_fails_without_publication(self):
        with tempfile.TemporaryDirectory(dir=os.environ['TMPDIR']) as tmp:
            root = Path(tmp)
            with patch.object(review, 'MODEL', root / 'missing.glb'), patch.object(review, 'OUT', root / 'viewer'):
                with self.assertRaises(FileNotFoundError):
                    review.prepare()
                self.assertFalse((root / 'viewer').exists())

    def test_ownership_change_refuses_publication(self):
        with tempfile.TemporaryDirectory(dir=os.environ['TMPDIR']) as tmp:
            with patch.object(review, 'TOKEN', 'not-the-owner'), patch.object(review, 'OUT', Path(tmp) / 'viewer'):
                with self.assertRaisesRegex(ValueError, 'ownership'):
                    review.prepare()
                self.assertFalse((Path(tmp) / 'viewer').exists())

    def test_failed_audit_refuses_publication(self):
        with tempfile.TemporaryDirectory(dir=os.environ['TMPDIR']) as tmp:
            root = Path(tmp)
            model = root / 'fixture.glb'
            model.write_bytes(b'fixture, not a real GLB')
            model.with_suffix('.asset.json').write_text(json.dumps({'sha256': hashlib.sha256(model.read_bytes()).hexdigest(), 'meshes': 1, 'triangles': 2}), encoding='utf8')
            with patch.object(review, 'MODEL', model), patch.object(review, 'OUT', root / 'viewer'), patch.object(review.validator, 'Audit') as auditor:
                auditor.return_value.run.return_value = {'errors': ['invalid'], 'warnings': [], 'statistics': {}}
                with self.assertRaisesRegex(ValueError, 'audit failed'):
                    review.prepare()
                self.assertFalse((root / 'viewer').exists())

    def test_contract_and_hash_rejection_with_fixture(self):
        with tempfile.TemporaryDirectory(dir=os.environ['TMPDIR']) as tmp:
            root = Path(tmp)
            model = root / 'fixture.glb'
            model.write_bytes(b'fixture, not a real GLB')
            meta = {'sha256': hashlib.sha256(model.read_bytes()).hexdigest(), 'meshes': 1, 'triangles': 2}
            model.with_suffix('.asset.json').write_text(json.dumps(meta), encoding='utf8')
            audit = {'errors': [], 'warnings': [], 'statistics': {'meshes': 1, 'triangles': 2}}
            with patch.object(review, 'MODEL', model), patch.object(review, 'OUT', root / 'viewer'), patch.object(review.validator, 'Audit') as auditor:
                auditor.return_value.run.return_value = audit
                page, runtime, returned, _ = review.prepare()
                self.assertEqual(returned, model)
                self.assertIn(b'urban-newsstand', page)
                self.assertIn('Quiosque de jornais'.encode('utf8'), page)
                self.assertIn(b'data-view="reverse"', page)
                self.assertIn(b"view==='reverse'", runtime)
                model.write_bytes(b'changed')
                with self.assertRaisesRegex(ValueError, 'provenance'):
                    review.prepare()
                self.assertEqual(auditor.call_count, 1)


if __name__ == '__main__':
    unittest.main(verbosity=2)
