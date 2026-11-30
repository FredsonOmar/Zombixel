"""Bounded retry regression; no GUI launched."""
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

spec = importlib.util.spec_from_file_location('footbridge_viewer', Path(__file__).with_name('viewer.py'))
viewer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(viewer)


class AtomicWriteTests(unittest.TestCase):
    def test_transient_permission_error_retries(self):
        writer = Mock(side_effect=[PermissionError('sharing'), None])
        with patch.object(viewer, '_atomic_write_once', writer), patch.object(viewer.time, 'sleep'):
            viewer.atomic_write_with_retry(Path('unused'), b'data')
        self.assertEqual(writer.call_count, 2)

    def test_permanent_permission_error_surfaces(self):
        writer = Mock(side_effect=PermissionError('permanent'))
        with patch.object(viewer, '_atomic_write_once', writer), patch.object(viewer.time, 'sleep'):
            with self.assertRaises(PermissionError):
                viewer.atomic_write_with_retry(Path('unused'), b'data')
        self.assertEqual(writer.call_count, 20)

    def test_other_error_is_not_retried(self):
        writer = Mock(side_effect=OSError('disk'))
        with patch.object(viewer, '_atomic_write_once', writer):
            with self.assertRaises(OSError):
                viewer.atomic_write_with_retry(Path('unused'), b'data')
        self.assertEqual(writer.call_count, 1)


if __name__ == '__main__':
    unittest.main()
