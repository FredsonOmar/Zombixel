"""Focused review-03 entry checks on the two actual GLBs."""
import sys, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
from validate import Audit

class EntryReview03(unittest.TestCase):
    def test_entries(self):
        for condition in ('conservado','envelhecido'):
            with self.subTest(condition=condition):
                a=Audit(ROOT/'assets/environment_3d/soviet_housing'/('bloco_baixo_video_'+condition+'.glb'))
                self.assertEqual(a.run()['errors'],[])
                meta=a.doc['nodes'][0]['extras']; c=meta['components']
                select=lambda name:[v for v in c if v['name']==name]
                self.assertEqual((meta['floors'],meta['facade_bays'],meta['body_width'],meta['body_depth']),(5,18,54,9))
                self.assertEqual(len(select('entrance_open_leaf')),3)
                self.assertTrue(all(v['angle_degrees']==48 for v in select('entrance_open_leaf')))
                self.assertEqual(len(select('vestibule_backing')),3)
                self.assertEqual(len(select('canopy_pier')),6)
                self.assertTrue(all(v['size'][0]==.36 for v in select('canopy_pier')))
                self.assertTrue(all(v['size'][1]==.11 for v in select('canopy_straight')))
                self.assertFalse(select('entrance_door'))
                self.assertFalse(select('door_center_seam'))
                self.assertFalse(a.doc.get('animations'))

if __name__=='__main__': unittest.main(verbosity=2)
