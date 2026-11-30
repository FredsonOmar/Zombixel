"""Focused adapter tests; no server or asset writes."""
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('cabin_viewer', Path(__file__).with_name('viewer.py'))
viewer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(viewer)


class ViewerTests(unittest.TestCase):
    def test_retry_then_success(self):
        with patch.object(viewer, '_atomic_write_once', side_effect=[PermissionError(), PermissionError(), None]) as write, patch.object(viewer.time, 'sleep') as sleep:
            viewer.atomic_write_with_retry(Path('ignored'), b'data')
        self.assertEqual(write.call_count, 3)
        self.assertEqual(sleep.call_count, 2)

    def test_retry_is_bounded(self):
        with patch.object(viewer, '_atomic_write_once', side_effect=PermissionError()) as write, patch.object(viewer.time, 'sleep') as sleep:
            with self.assertRaises(PermissionError):
                viewer.atomic_write_with_retry(Path('ignored'), b'data')
        self.assertEqual(write.call_count, 20)
        self.assertEqual(sleep.call_count, 19)

    def test_other_errors_are_not_retried(self):
        with patch.object(viewer, '_atomic_write_once', side_effect=ValueError('failure')) as write:
            with self.assertRaises(ValueError):
                viewer.atomic_write_with_retry(Path('ignored'), b'data')
        self.assertEqual(write.call_count, 1)

    def test_missing_model_fails_explicitly(self):
        with patch.object(viewer, 'MODEL', Path(__file__).parent / 'nonexistent-test-model.glb'):
            with self.assertRaisesRegex(FileNotFoundError, 'GLB'):
                viewer.prepare()


if __name__ == '__main__':
    unittest.main()
