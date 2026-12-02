"""Resource checks and derivative tangent negative controls, no engine."""
import unittest,importlib.util,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'ferramentas/structure_completion_batch'))
from tangent_check import triangle_basis,audit_tangent_basis
spec=importlib.util.spec_from_file_location('gltf_audit',ROOT/'ferramentas/soviet_housing/validate.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
spec2=importlib.util.spec_from_file_location('chimney_validate',ROOT/'ferramentas/industrial_brick_chimney/validate.py');validate=importlib.util.module_from_spec(spec2);spec2.loader.exec_module(validate)
class ResourceTests(unittest.TestCase):
 def test_derivative_controls(self):
  p=[(0,0,0),(1,0,0),(0,1,0)];uv=[(0,0),(1,0),(0,1)];n=[(0,0,1)]*3;t=[(1,0,0,1)]*3
  self.assertEqual(triangle_basis(p,uv,n,t)['bad_corners'],0)
  self.assertGreater(triangle_basis(p,uv,n,[(1,0,0,-1)]*3)['bad_corners'],0)
  self.assertGreater(triangle_basis(p,uv,n,[(0,1,0,1)]*3)['bad_corners'],0)
  self.assertTrue(triangle_basis(p,[(0,0)]*3,n,t)['uv_degenerate'])
 def test_real_derivatives(self):
  a=module.Audit(ROOT/'output/industrial-brick-chimney/candidate.glb');a.container();a.make_views();res=audit_tangent_basis(a);self.assertTrue(res['passed'],res)
 def test_geometry_and_images(self):
  r=validate.check(ROOT/'output/industrial-brick-chimney/candidate.glb');self.assertEqual(r['status'],'pass');self.assertEqual(r['cavity_samples'],48);self.assertGreater(len(r['images']),0)
if __name__=='__main__':unittest.main()
