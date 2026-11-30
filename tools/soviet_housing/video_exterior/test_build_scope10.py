"""Output/owner safety for the current recipe; no models are generated here."""
import json
import os
from pathlib import Path
import runpy
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
BUILDER = Path(__file__).with_name('build.py')
ROUND = ROOT / 'output/soviet-housing-video-exterior/review-10'


class BuildScope10(unittest.TestCase):
    def load_builder(self, override=None):
        env = {k: v for k, v in os.environ.items() if k not in ('HOUSING09_OUT', 'HOUSING10_OUT')}
        env['HOUSING09_OUT'] = str(ROOT / 'output/soviet-housing-video-exterior/review-09/candidate')
        if override is not None:
            env['HOUSING10_OUT'] = str(override)
        with patch.dict(os.environ, env, clear=True):
            return runpy.run_path(str(BUILDER), run_name='review10_scope_probe')

    def test_default_and_obsolete_environment_cannot_overwrite_review09(self):
        module = self.load_builder()
        self.assertEqual(module['OUT'], ROUND / 'candidate')

    def test_current_output_override_remains_supported(self):
        destination = ROUND / 'scope-probe-no-write'
        self.assertEqual(self.load_builder(destination)['OUT'], destination)
        self.assertFalse(destination.exists())

    def test_foreign_current_owner_is_rejected_before_build(self):
        module = self.load_builder()
        original = Path.read_text
        current_claim = ROUND / 'production-claim.json'

        def read(path, *args, **kwargs):
            if path == current_claim:
                return json.dumps({'owner': 'synthetic-foreign-owner'})
            return original(path, *args, **kwargs)

        with patch.object(Path, 'read_text', read):
            with self.assertRaisesRegex(RuntimeError, 'Review10 owner changed'):
                module['assert_owned']()


if __name__ == '__main__':
    unittest.main(verbosity=2)
