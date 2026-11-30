"""Synthetic negative controls for geometry.py; run: python test_geometry.py."""
import unittest
import geometry


def box(x0, x1, y0, y1, z0, z1):
    v = [(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),
         (x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
    faces = [(0,2,1),(0,3,2),(4,5,6),(4,6,7),(0,1,5),(0,5,4),
             (1,2,6),(1,6,5),(2,3,7),(2,7,6),(3,0,4),(3,4,7)]
    return [tuple(v[i] for i in f) for f in faces]


class Controls(unittest.TestCase):
    def test_contact_and_raised_control(self):
        lower = box(-1,1,-1,1,0,1)
        self.assertTrue(geometry.contact(lower, box(-.4,.4,-.4,.4,1,2))['pass'])
        self.assertFalse(geometry.contact(lower, box(-.4,.4,-.4,.4,1.3,2.3))['pass'])

    def test_no_filled_aabb_false_support(self):
        solid = box(-1,1,-1,1,0,1)
        # Corner columns preserve the original bounds but remove the central support.
        hollow = sum((box(x,x+.1,y,y+.1,0,1) for x in (-1,.9) for y in (-1,.9)), [])
        self.assertEqual(geometry.bounds(solid), geometry.bounds(hollow))
        upper = box(-.4,.4,-.4,.4,1,2)
        self.assertTrue(geometry.contact(solid, upper)['pass'])
        self.assertFalse(geometry.contact(hollow, upper)['pass'])

    def test_opening_and_filled_wall_control(self):
        glass = box(-.7,.7,-.02,.02,.5,1.5)
        frame = box(-1,-.8,-.1,.1,0,2)+box(.8,1,-.1,.1,0,2)+box(-.8,.8,-.1,.1,0,.4)+box(-.8,.8,-.1,.1,1.6,2)
        blocked = box(-1,1,-.1,.1,0,2)
        self.assertEqual(geometry.bounds(frame), geometry.bounds(blocked))
        self.assertTrue(geometry.aperture(glass, frame)['pass'])
        self.assertFalse(geometry.aperture(glass, blocked)['pass'])

    def test_missing_labels_fail(self):
        self.assertFalse(geometry.audit({})['pass'])

    def test_aperture_not_vacuous(self):
        # Four corner bits have the same bounds as a panel but no sampled centre.
        corners = sum((box(x,x+.05,-.02,.02,z,z+.05) for x in (-1,.95) for z in (0,1.95)), [])
        walls = box(-2,-1.2,-.1,.1,0,2)
        self.assertFalse(geometry.aperture(corners, walls)['pass'])


if __name__ == '__main__': unittest.main(verbosity=2)
