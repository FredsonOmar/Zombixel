"""Synthetic controls for ramp triangle audit; no staged asset required."""
import unittest
import numpy as np
import geometry as g


def box(x0,x1,y0,y1,z0,z1):
    v=np.array([[x0,y0,z0],[x1,y0,z0],[x1,y1,z0],[x0,y1,z0],[x0,y0,z1],[x1,y0,z1],[x1,y1,z1],[x0,y1,z1]],float)
    f=[[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],[3,7,6],[3,6,2],[0,4,7],[0,7,3],[1,2,6],[1,6,5]]
    return v[f]


def fixture():
    ramp=box(-3,2,-.1,0,-1.2,1.2)
    ramp[:,:,1] = np.where(ramp[:,:,1] < -.05, 0, (ramp[:,:,0]+3)*.2)
    result={'BODY_RAMP':ramp,'BODY_PLATFORM':box(2,3,0,1,-1.2,1.2), 'GRIP_0':box(0,.05,.6,.62,-.7,.7)}
    for s,z in [('L',-.95),('R',.95)]:
        for i,x in enumerate((-2,2.5)):
            post=box(x-.08,x+.08,0,2.1,z-.08,z+.08)
            base = post[:,:,1] == 0
            post[:,:,1][base] = np.minimum(1, (post[:,:,0][base]+3)*.2)
            result[f'POST_{s}_{i}']=post
        result[f'RAIL_{s}_0']=box(-2.1,2.6,1.6,1.7,z-.06,z+.06)
    return result


class AuditTests(unittest.TestCase):
    def assert_bad(self, meshes, text):
        result=g.validate(meshes)
        self.assertFalse(result['ok'], result)
        self.assertTrue(any(text in e for e in result['errors']),result)

    def test_positive(self):
        result=g.validate(fixture()); self.assertTrue(result['ok'],result)

    def test_missing_real_deck_support(self):
        m=fixture(); m['POST_L_0'][:,:,1] += 3
        self.assert_bad(m,'POST_L_0 lacks triangle deck support')

    def test_buried_post(self):
        m=fixture(); m['POST_L_0'][:,:,1] -= .1
        self.assert_bad(m,'POST_L_0 lacks triangle deck support')

    def test_flat_base_on_slope(self):
        m=fixture(); p=m['POST_L_0']; p[:,:,1][p[:,:,1] < 1] = .2
        self.assert_bad(m,'POST_L_0 lacks triangle deck support')

    def test_unsupported_rail_end(self):
        m=fixture(); m['RAIL_L_0'] = box(-2.1,2.9,1.6,1.7,-1.01,-.89)
        self.assert_bad(m,'RAIL_L_0 end lacks triangle endpoint support')

    def test_adjacent_rail_support(self):
        m=fixture()
        m['RAIL_L_0'] = box(-2.1,.2,1.6,1.7,-1.01,-.89)
        m['RAIL_L_1'] = box(.18,2.6,1.6,1.7,-1.01,-.89)
        result=g.validate(m); self.assertTrue(result['ok'],result)

    def test_tall_grip_obstructs_passage(self):
        m=fixture(); m['GRIP_0'] = box(.1,.2,.62,1.8,-.7,.7)
        self.assert_bad(m,'passage obstruction')

    def test_missing_rail_mount(self):
        m=fixture(); m['RAIL_L_0'][:,:,1] += 3
        self.assert_bad(m,'POST_L_0 lacks triangle rail mount')

    def test_reverse_slope(self):
        m=fixture(); m['BODY_RAMP'][:,:,1] *= -1
        self.assert_bad(m,'not continuously ascending')

    def test_floating_toe(self):
        m=fixture(); m['BODY_RAMP'][:,:,1] += .5
        self.assert_bad(m,'no sampled ground contact')

    def test_missing_landing(self):
        m=fixture(); m['BODY_PLATFORM']=box(2,2.3,.9,1,-1.2,1.2)
        self.assert_bad(m,'landing coverage missing')

    def test_obstruction(self):
        m=fixture(); m['OBSTRUCTION']=box(.1,.2,.6,2,-.8,.8)
        self.assert_bad(m,'passage obstruction')

    def test_bbox_is_not_triangle_support(self):
        m=fixture(); m['POST_L_0'][:,:,0] += 2
        m['RAIL_L_0'] = np.concatenate((box(-2.1,-1,1.6,1.7,-1.01,-.89), box(1,2.6,1.6,1.7,-1.01,-.89)))
        self.assert_bad(m,'POST_L_0 lacks triangle rail mount')

    def test_line_triangle_not_aabb(self):
        tri=np.array([[[0,0,0],[1,0,0],[0,0,1]]],float)
        self.assertEqual(g.hits(tri,.9,.9),[])
        self.assertEqual(g.hits(tri,.1,.1),[0.])


if __name__ == '__main__':
    unittest.main(verbosity=2)
