"""Focused viewer adapter guards; no browser or model generation."""
import importlib.util
import hashlib
import json
from pathlib import Path
import unittest
from unittest import mock

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('gantry_viewer_test_target', HERE/'viewer_adapter.py')
viewer=importlib.util.module_from_spec(spec)
spec.loader.exec_module(viewer)
CLAIM=json.loads((HERE/'ownership.json').read_text(encoding='utf-8'))


class ViewerGuards(unittest.TestCase):
    def test_real_claim(self):
        viewer.check_owner()

    def test_reserved_and_published_owner(self):
        for status in ['reserved','published_for_visual_review_not_engine_integrated']:
            with self.subTest(status=status), mock.patch.object(Path,'read_text',return_value=json.dumps({**CLAIM,'status':status})):
                viewer.check_owner()

    def test_wrong_identity_and_released_rejected(self):
        for key,value in [('asset_id','foreign_asset'),('owner','foreign_owner'),('token','foreign_token'),('status','released')]:
            with self.subTest(key=key), mock.patch.object(Path,'read_text',return_value=json.dumps({**CLAIM,key:value})):
                with self.assertRaises(RuntimeError):
                    viewer.check_owner()

    def test_template_exact_match(self):
        self.assertEqual(viewer.replace_once('one anchor only','anchor','result'),'one result only')
        for source in ['no match','anchor anchor']:
            with self.assertRaises(ValueError):
                viewer.replace_once(source,'anchor','result')

    def test_transient_atomic_write(self):
        with mock.patch.object(viewer,'_original_atomic_write',side_effect=[PermissionError('busy'),None]) as writer, mock.patch.object(viewer.time,'sleep') as sleep:
            self.assertIsNone(viewer.atomic_write_retry(Path('not_written'),b'test'))
            self.assertEqual(writer.call_count,2)
            sleep.assert_called_once_with(.05)

    def test_permanent_atomic_write_surfaces(self):
        with mock.patch.object(viewer,'_original_atomic_write',side_effect=PermissionError('busy')) as writer, mock.patch.object(viewer.time,'sleep'):
            with self.assertRaises(PermissionError):
                viewer.atomic_write_retry(Path('not_written'),b'test')
            self.assertEqual(writer.call_count,20)

    def test_other_error_not_swallowed(self):
        with mock.patch.object(viewer,'_original_atomic_write',side_effect=ValueError('not permission')) as writer:
            with self.assertRaises(ValueError):
                viewer.atomic_write_retry(Path('not_written'),b'test')
            self.assertEqual(writer.call_count,1)

    def test_missing_canonical_model_surfaces(self):
        model=mock.Mock()
        model.is_file.return_value=False
        with mock.patch.object(viewer,'MODEL',model), mock.patch.object(viewer,'atomic_write_retry') as writer:
            with self.assertRaisesRegex(FileNotFoundError,'Modelo GLB'):
                viewer.prepare()
            writer.assert_not_called()

    def test_missing_metadata_surfaces(self):
        model=mock.Mock()
        model.is_file.return_value=True
        model.with_suffix.return_value.is_file.return_value=False
        with mock.patch.object(viewer,'MODEL',model), mock.patch.object(viewer,'atomic_write_retry') as writer:
            with self.assertRaisesRegex(FileNotFoundError,'Metadados finais'):
                viewer.prepare()
            writer.assert_not_called()

    def test_real_glb_mismatched_metadata_rejected_before_page_write(self):
        # Read-only real fixture; fake metadata below is a negative test, not delivery evidence.
        fixture=viewer.ROOT/'assets/environment_3d/plaza_stone_obelisk/obelisco_praca.glb'
        raw=fixture.read_bytes()
        digest=hashlib.sha256(raw).hexdigest()
        meshes=viewer.lifecycle.validate_glb(raw)
        for metadata in [{'sha256':'deliberately_wrong','meshes':meshes},{'sha256':digest,'meshes':meshes+1}]:
            model=mock.Mock()
            model.is_file.return_value=True
            model.read_bytes.return_value=raw
            model.with_suffix.return_value.is_file.return_value=True
            model.with_suffix.return_value.read_text.return_value=json.dumps(metadata)
            with self.subTest(metadata=metadata), mock.patch.object(viewer,'MODEL',model), mock.patch.object(viewer,'atomic_write_retry') as writer:
                with self.assertRaisesRegex(ValueError,'GLB diverge'):
                    viewer.prepare()
                writer.assert_not_called()


if __name__=='__main__':
    unittest.main(verbosity=2)
