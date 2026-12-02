"""Publication write guards only; these fixtures are not model acceptance."""
from pathlib import Path
import importlib.util
import json
import tempfile
import unittest
from unittest.mock import patch

SPEC=importlib.util.spec_from_file_location('drinking_fountain_publication',Path(__file__).with_name('publish.py'))
PUBLISH=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PUBLISH)
SCRATCH=Path('C:/Users/Freds/AppData/Local/hermes/cache/scratch')

class PublicationGuards(unittest.TestCase):
    def setUp(self):
        self.workspace=tempfile.TemporaryDirectory(prefix='drinking_fountain-publication-fixture-',dir=SCRATCH)
        self.root=Path(self.workspace.name)
        self.target=self.root/'fixture.bin'
    def tearDown(self):
        self.workspace.cleanup()
    def test_new_write_exact(self):
        PUBLISH.atomic_new_or_same(self.target,b'fixture-only')
        self.assertEqual(self.target.read_bytes(),b'fixture-only')
        self.assertEqual(list(self.root.iterdir()),[self.target])
    def test_identical_revision_does_not_replace(self):
        self.target.write_bytes(b'fixture-only')
        with patch.object(PUBLISH.os,'rename',side_effect=AssertionError('should reuse')):
            PUBLISH.atomic_new_or_same(self.target,b'fixture-only')
        self.assertEqual(self.target.read_bytes(),b'fixture-only')
    def test_changed_revision_refused(self):
        self.target.write_bytes(b'protected-fixture')
        with self.assertRaises(FileExistsError):
            PUBLISH.atomic_new_or_same(self.target,b'different-fixture')
        self.assertEqual(self.target.read_bytes(),b'protected-fixture')
        self.assertEqual(list(self.root.iterdir()),[self.target])
    def test_rename_error_propagates_and_cleans_temporary(self):
        with patch.object(PUBLISH.os,'rename',side_effect=PermissionError('synthetic fixture denial')):
            with self.assertRaises(PermissionError):
                PUBLISH.atomic_new_or_same(self.target,b'fixture-only')
        self.assertFalse(self.target.exists())
        self.assertEqual(list(self.root.iterdir()),[])
    def test_sync_error_propagates_and_cleans_temporary(self):
        with patch.object(PUBLISH.os,'fsync',side_effect=OSError('synthetic fixture sync failure')):
            with self.assertRaises(OSError):
                PUBLISH.atomic_new_or_same(self.target,b'fixture-only')
        self.assertFalse(self.target.exists())
        self.assertEqual(list(self.root.iterdir()),[])

    def test_empty_recipe_evidence_rejected_before_validators(self):
        # Deliberately invalid fixture: never a usable or delivered model.
        (self.root/'build.py').write_text('def claim(): pass\n',encoding='utf-8')
        candidate=self.root/'corrected.glb'
        candidate.write_bytes(b'invalid-test-fixture-not-a-model')
        (self.root/'candidate.asset.json').write_text(json.dumps({
            'sha256':PUBLISH.sha(candidate),'recipe_hashes':{},'dependency_hashes':{}
        }),encoding='utf-8')
        with patch.multiple(PUBLISH,R=self.root,T=self.root,O=self.root):
            with patch.object(PUBLISH.subprocess,'run',side_effect=AssertionError('validator reached with empty evidence')):
                with self.assertRaisesRegex(ValueError,'Missing required recipe evidence'):
                    PUBLISH.main()

if __name__=='__main__':
    unittest.main(verbosity=2)
