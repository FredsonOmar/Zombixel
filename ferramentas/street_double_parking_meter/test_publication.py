"""Publication write guards only; these fixtures are not model acceptance."""
from pathlib import Path
import importlib.util
import json
import tempfile
import unittest
from unittest.mock import patch

SPEC=importlib.util.spec_from_file_location('parkingmeter_publication',Path(__file__).with_name('publish.py'))
PUBLISH=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PUBLISH)
SCRATCH=Path('C:/Users/Freds/AppData/Local/hermes/cache/scratch')

class PublicationGuards(unittest.TestCase):
    def setUp(self):
        self.workspace=tempfile.TemporaryDirectory(prefix='parkingmeter-publication-fixture-',dir=SCRATCH)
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

    def test_missing_required_helper_rejected_before_validators(self):
        (self.root/'build.py').write_text('def claim(): pass\n',encoding='utf-8')
        for name in ['build_all.py','audit_export.py','test_geometry.py']:
            (self.root/name).write_text('# explicitly invalid test fixture\n',encoding='utf8')
        candidate=self.root/'corrected.glb';candidate.write_bytes(b'invalid-test-fixture-not-a-model')
        dependencies=['ferramentas/street_double_parking_meter/geometry_acceptance.py','ferramentas/public_outdoor_shower/test_geometry.py','ferramentas/playground_stepping_pods/test_geometry.py','ferramentas/roadside_return_point/audit.py','ferramentas/plaza_clock_tower/roof_check.py','ferramentas/park_drinking_fountain/validate_supports.py','ferramentas/hospital_laboratory/audit.py']
        for missing in dependencies:
            meta={'sha256':PUBLISH.sha(candidate),'recipe_hashes':{n:PUBLISH.sha(self.root/n) for n in ['build.py','build_all.py','audit_export.py','test_geometry.py']},'dependency_hashes':{n:'deliberately-invalid' for n in dependencies if n!=missing}}
            (self.root/'candidate.asset.json').write_text(json.dumps(meta),encoding='utf8')
            with self.subTest(missing=missing),patch.multiple(PUBLISH,R=self.root,T=self.root,O=self.root):
                with patch.object(PUBLISH.subprocess,'run',side_effect=AssertionError('validator reached')):
                    with self.assertRaisesRegex(ValueError,'Missing required dependency evidence'):
                        PUBLISH.main()

if __name__=='__main__':
    unittest.main(verbosity=2)
