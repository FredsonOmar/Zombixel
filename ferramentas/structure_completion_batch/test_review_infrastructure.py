"""Isolated infrastructure unit tests; not model/gameplay/browser evidence."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import review


class ReviewInfrastructure(unittest.TestCase):
    def test_transient_permission_error_is_retried(self):
        with patch.object(review,'atomic_write',side_effect=[PermissionError('temporary sharing violation'),None]) as write, patch.object(review.time,'sleep') as sleep:
            review.write_state(Path('synthetic-test-not-written.json'),b'fixture')
            self.assertEqual(write.call_count,2)
            sleep.assert_called_once_with(.05)

    def test_permanent_permission_error_is_not_hidden(self):
        with patch.object(review,'atomic_write',side_effect=PermissionError('permanent')) as write, patch.object(review.time,'sleep'):
            with self.assertRaises(PermissionError):
                review.write_state(Path('synthetic-test-not-written.json'),b'fixture')
            self.assertEqual(write.call_count,6)

    def test_unrelated_io_error_is_not_retried(self):
        with patch.object(review,'atomic_write',side_effect=OSError('disk error')) as write, patch.object(review.time,'sleep') as sleep:
            with self.assertRaises(OSError):
                review.write_state(Path('synthetic-test-not-written.json'),b'fixture')
            self.assertEqual(write.call_count,1)
            sleep.assert_not_called()

    def test_missing_inventory_cannot_open_as_success(self):
        with tempfile.TemporaryDirectory(prefix='batch-review-test-',dir=Path('C:/Users/Freds/AppData/Local/hermes/cache/scratch')) as d:
            with patch.object(review,'INVENTORY',Path(d)/'missing.json'):
                with self.assertRaises(FileNotFoundError):
                    review.prepare()


if __name__=='__main__':
    unittest.main(verbosity=2)
