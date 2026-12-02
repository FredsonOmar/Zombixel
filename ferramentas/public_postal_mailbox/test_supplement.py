"""Focused execution checks for the supplemental mailbox observer."""
import unittest
import numpy as np
import validate_supplement as S

class SupplementTests(unittest.TestCase):
 def test_real_candidate_and_controls(self):
  result=S.checks()
  self.assertEqual(result['material_mutations'],3)
  self.assertGreater(len(result['interface_contact_triangle_controls']),0)
  self.assertEqual(len(result['underbody_free_rays_and_blockers']),12)
  self.assertEqual(len(result['pipeline_lifecycle']),7)
  self.assertEqual(result['recipe_missing_controls'],12)
 def test_datum_observer_rejects_translation(self):
  audit=S.G.pods.road.RoadAudit(S.MODEL);audit.run();raw,_=S.G.pods.extract(audit);parts,_=S.G.match(raw)
  S.datum(parts)
  with self.assertRaises(AssertionError):S.datum({k:v+np.array([0,.03,0]) for k,v in parts.items()})
 def test_reject_helper_fails_on_false_negative(self):
  with self.assertRaises(AssertionError):S.rejected(lambda:None)

if __name__=='__main__':unittest.main()
