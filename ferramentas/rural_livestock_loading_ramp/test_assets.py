"""Focused offline resource negative controls."""
import importlib.util
from pathlib import Path
import unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('ramp_validate',ROOT/'ferramentas/rural_livestock_loading_ramp/validate.py')
v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
class ResourceTests(unittest.TestCase):
 def test_candidate(self):
  r=v.check();self.assertEqual(r['status'],'pass');self.assertGreater(r['tangent_corners'],0);self.assertTrue(r['sources'])
 def test_tangent_w_and_uv_negative(self):
  p=np.array([[0.,0,0],[1,0,0],[0,1,0]]);n=np.tile([0.,0,1],(3,1));uv=np.array([[0.,0],[1,0],[0,1]]);ix=np.array([[0,1,2]]);t=np.tile([1.,0,0,1],(3,1))
  self.assertEqual(v.base.tangent_stats(p,n,t,uv,ix)['wrong_handedness'],0)
  t[:,3]=-1;self.assertGreater(v.base.tangent_stats(p,n,t,uv,ix)['wrong_handedness'],0)
  self.assertGreater(v.base.tangent_stats(p,n,t,np.zeros((3,2)),ix)['uv_degenerate_triangles'],0)
 def test_missing_provenance(self):
  with self.assertRaises((FileNotFoundError,ValueError)):v.check_provenance(ROOT/'nonexistent-ramp-provenance.json')
if __name__=='__main__':unittest.main(verbosity=2)
