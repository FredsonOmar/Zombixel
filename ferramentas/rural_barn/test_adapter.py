"""Adapter contract checks using an existing unrelated GLB, never modifying it."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('barn_review', ROOT / 'ferramentas/rural_barn/review.py')
review = importlib.util.module_from_spec(spec)
spec.loader.exec_module(review)


class AdapterChecks(unittest.TestCase):
    def test_existing_model_and_viewer_anchors(self):
        fixture = ROOT / 'assets/environment_3d/workshop_shed/galpao_oficina.glb'
        with tempfile.TemporaryDirectory() as tmp, patch.object(review, 'MODEL', fixture), patch.object(review, 'OUT', Path(tmp)):
            page, runtime, path, meta = review.prepare()
            self.assertEqual(path, fixture)
            self.assertEqual(meta['meshes'], review.lifecycle.validate_glb(path.read_bytes()))
            self.assertIn(b'/asset.glb', page)
            self.assertIn(b'data-view="reverse"', page)
            self.assertIn(b"if(view==='reverse')", runtime)
            self.assertNotIn(b'__MODEL_JSON__', page)

    def test_missing_model_is_explicit(self):
        with patch.object(review, 'MODEL', ROOT / 'ferramentas/rural_barn/no-such-model.glb'):
            with self.assertRaisesRegex(FileNotFoundError, 'não publicado'):
                review.prepare()

    def test_changed_shared_anchor_fails(self):
        with self.assertRaisesRegex(ValueError, 'anchor changed'):
            review.replace_once('nothing', 'expected', 'replacement')


if __name__ == '__main__':
    unittest.main(verbosity=2)
