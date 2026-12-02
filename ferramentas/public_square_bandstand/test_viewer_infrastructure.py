"""Bounded retry and shared-renderer contract tests; not gameplay tests."""
from pathlib import Path
import os
import tempfile
import unittest
from unittest.mock import Mock, patch
import review

SCRATCH = Path(os.environ.get('TMPDIR', 'C:/Users/Freds/AppData/Local/hermes/cache/scratch'))


class ViewerInfrastructureTests(unittest.TestCase):
    def test_transient_permission_error_retries(self):
        writer = Mock(side_effect=[PermissionError('busy'), None])
        with patch.object(review, '_base_atomic_write', writer), patch.object(review.time, 'sleep'):
            review.atomic_write(Path('unused'), b'x')
        self.assertEqual(writer.call_count, 2)

    def test_permanent_permission_error_surfaces(self):
        writer = Mock(side_effect=PermissionError('busy'))
        with patch.object(review, '_base_atomic_write', writer), patch.object(review.time, 'sleep'):
            with self.assertRaises(PermissionError):
                review.atomic_write(Path('unused'), b'x')
        self.assertEqual(writer.call_count, 6)

    def test_unrelated_error_not_retried(self):
        writer = Mock(side_effect=ValueError('bad'))
        with patch.object(review, '_base_atomic_write', writer):
            with self.assertRaises(ValueError):
                review.atomic_write(Path('unused'), b'x')
        self.assertEqual(writer.call_count, 1)

    def test_missing_or_ambiguous_shared_anchor_surfaces(self):
        for text in ('none', 'anchor anchor'):
            with self.assertRaises(ValueError):
                review.replace_once(text, 'anchor', 'replacement')
        self.assertEqual(review.replace_once('anchor!', 'anchor', 'replacement'), 'replacement!')

    def test_real_atomic_writer(self):
        with tempfile.TemporaryDirectory(prefix='bandstand-viewer-test-', dir=SCRATCH) as temp:
            target = Path(temp) / 'state.json'
            review.atomic_write(target, b'{"ok": true}')
            self.assertEqual(target.read_bytes(), b'{"ok": true}')
            review.atomic_write(target, b'{"ok": false}')
            self.assertEqual(target.read_bytes(), b'{"ok": false}')


if __name__ == '__main__':
    unittest.main(verbosity=2)
