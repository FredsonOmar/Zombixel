"""Offline board inventory contract; no model, render or browser acceptance."""
from pathlib import Path
import importlib.util
import unittest

spec=importlib.util.spec_from_file_location('jersey_barrier_board_contract',Path(__file__).with_name('build_delivery_board.py'))
board=importlib.util.module_from_spec(spec);spec.loader.exec_module(board)

class BoardInventory(unittest.TestCase):
    def records(self):return [{'view':view} for view in ('hero','reverse','roof','detail')]
    def test_complete_set_is_accepted(self):
        self.assertEqual(set(board.validate_views(self.records())),{'hero','reverse','roof','detail'})
    def test_missing_view_is_rejected(self):
        with self.assertRaises(ValueError):board.validate_views(self.records()[:-1])
    def test_extra_view_is_rejected(self):
        with self.assertRaises(ValueError):board.validate_views(self.records()+[{'view':'unexpected'}])
    def test_duplicate_is_not_hidden_by_set(self):
        with self.assertRaises(ValueError):board.validate_views(self.records()[:-1]+[{'view':'hero'}])
    def test_order_does_not_change_view_identity(self):
        records=list(reversed(self.records()))
        result=board.validate_views(records)
        self.assertEqual(result['detail'],{'view':'detail'})
        self.assertEqual(result['hero'],{'view':'hero'})

if __name__=='__main__':unittest.main(verbosity=2)
