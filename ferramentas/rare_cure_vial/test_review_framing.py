"""Small vial presentation must fit its actual bounds, not a .2m radius floor."""
from unittest.mock import patch
import unittest
import review

class Framing(unittest.TestCase):
    def test_runtime_uses_actual_small_prop_bounds(self):
        with patch.object(review.shared,'atomic_write'):
            _,runtime,_,_=review.prepare()
        code=runtime.decode('utf8')
        self.assertNotIn('height=Math.max(size.y,.1);radius=Math.max(fitted.getBoundingSphere(new THREE.Sphere()).radius,.2);',code,'Large-prop clamps leave the vial tiny in its viewer')
        self.assertIn('height=Math.max(size.y,1e-4);radius=Math.max(fitted.getBoundingSphere(new THREE.Sphere()).radius,1e-4);',code)

if __name__=='__main__':unittest.main(verbosity=2)
