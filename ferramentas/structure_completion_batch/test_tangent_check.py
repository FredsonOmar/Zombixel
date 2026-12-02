"""Synthetic mathematical controls for the independent tangent checker."""
import unittest
from tangent_check import triangle_basis


class TangentControls(unittest.TestCase):
    def setUp(self):
        self.p=[(0,0,0),(1,0,0),(0,1,0)]
        self.uv=[(0,0),(1,0),(0,1)]
        self.n=[(0,0,1)]*3
        self.t=[(1,0,0,1)]*3

    def test_correct_basis_passes(self):
        r=triangle_basis(self.p,self.uv,self.n,self.t)
        self.assertEqual(r['bad_corners'],0)
        self.assertEqual(r['checked_corners'],3)

    def test_flipped_handedness_fails(self):
        r=triangle_basis(self.p,self.uv,self.n,[(1,0,0,-1)]*3)
        self.assertEqual(r['bad_corners'],3)

    def test_wrong_tangent_direction_fails(self):
        r=triangle_basis(self.p,self.uv,self.n,[(0,1,0,1)]*3)
        self.assertEqual(r['bad_corners'],3)

    def test_degenerate_uvs_fail(self):
        r=triangle_basis(self.p,[(0,0)]*3,self.n,self.t)
        self.assertTrue(r['uv_degenerate'])

    def test_skew_valid_uv_basis_is_not_falsely_rejected(self):
        # x = u + 2v, y = v; T=(1,0), B=(2,1) is legitimately nonorthogonal.
        points=[(0,0,0),(1,0,0),(2,1,0)]
        r=triangle_basis(points,self.uv,self.n,self.t)
        self.assertEqual(r['bad_corners'],0)
        self.assertGreater(r['min_signed_bitangent_alignment'],0)
        self.assertLess(r['min_signed_bitangent_alignment'],.99)


if __name__=='__main__':
    unittest.main(verbosity=2)
