"""Offline contracts; do not launch a browser or require a generated model."""
from pathlib import Path
import importlib.util
import unittest
from unittest.mock import Mock, patch

spec=importlib.util.spec_from_file_location('inclined_conveyor_review_under_test',Path(__file__).with_name('review.py'))
review=importlib.util.module_from_spec(spec);spec.loader.exec_module(review)

class Infrastructure(unittest.TestCase):
    def test_permission_retry_recovers(self):
        writer=Mock(side_effect=[PermissionError('busy'),PermissionError('busy'),None])
        with patch.object(review,'original_atomic',writer),patch.object(review.time,'sleep'):
            review.atomic_write('unused',b'fixture')
        self.assertEqual(writer.call_count,3)
        writer.assert_called_with('unused',b'fixture')

    def test_permanent_permission_error_propagates(self):
        writer=Mock(side_effect=PermissionError('denied'))
        with patch.object(review,'original_atomic',writer),patch.object(review.time,'sleep'):
            with self.assertRaises(PermissionError):review.atomic_write('unused',b'fixture')
        self.assertEqual(writer.call_count,6)

    def test_other_error_does_not_retry(self):
        writer=Mock(side_effect=OSError('unrelated failure'))
        with patch.object(review,'original_atomic',writer):
            with self.assertRaisesRegex(OSError,'unrelated failure'):review.atomic_write('unused',b'fixture')
        self.assertEqual(writer.call_count,1)

    def test_template_anchor_must_be_unique(self):
        self.assertEqual(review.replace_once('a KEY b','KEY','ok'),'a ok b')
        for text in ('no anchor','KEY KEY'):
            with self.assertRaises(ValueError):review.replace_once(text,'KEY','ok')

    def test_same_owner_can_open_after_delivery(self):
        import json
        for status in ('reserved','visual_resource_delivered_human_engine_integration_pending'):
            claim={'asset_id':review.ASSET_ID,'owner':review.OWNER,'status':status}
            with patch.object(Path,'read_text',return_value=json.dumps(claim)):
                self.assertEqual(review.check_claim(),claim)

    def test_foreign_owner_or_disallowed_status_rejected(self):
        import json
        base={'asset_id':review.ASSET_ID,'owner':review.OWNER,'status':'reserved'}
        for key,value in (('owner','other-task'),('asset_id','other-asset'),('status','released')):
            claim={**base,key:value}
            with patch.object(Path,'read_text',return_value=json.dumps(claim)):
                with self.assertRaises(ValueError):review.check_claim()

if __name__=='__main__':unittest.main(verbosity=2)
