"""Board CLI input controls; no asset/viewer/worker files are read."""
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('parent_board', Path(__file__).with_name('build_board.py'))
board = importlib.util.module_from_spec(spec)
spec.loader.exec_module(board)


class BoardInputTests(unittest.TestCase):
    def test_explicit_pair(self):
        self.assertEqual(board.pairs(['test=example.png']), {'test': Path('example.png')})

    def test_duplicate_id_rejected(self):
        with self.assertRaises(ValueError):
            board.pairs(['test=a.png', 'test=b.png'])

    def test_missing_separator_rejected(self):
        with self.assertRaises(ValueError):
            board.pairs(['test.png'])

    def test_empty_path_rejected(self):
        with self.assertRaises(ValueError):
            board.pairs(['test='])


if __name__ == '__main__':
    unittest.main()
