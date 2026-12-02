"""Visible decorative details must be seated on their actual supporting mesh."""
import math
import unittest
from test_m9_animation_assets import animated
from test_m9_assets import values


def surface(doc, data, node, x, y, sign, outer=True):
    hits = []
    for primitive in doc['meshes'][node['mesh']]['primitives']:
        pts = values(doc, data, primitive['attributes']['POSITION'])
        ids = [v[0] for v in values(doc, data, primitive['indices'])]
        for i in range(0, len(ids), 3):
            a, b, c = [pts[j] for j in ids[i:i+3]]
            d = (b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
            if abs(d) < 1e-10:
                continue
            u = ((b[1]-c[1])*(x-c[0])+(c[0]-b[0])*(y-c[1]))/d
            v = ((c[1]-a[1])*(x-c[0])+(a[0]-c[0])*(y-c[1]))/d
            if min(u, v) >= -1e-5 and u+v <= 1+1e-5:
                hits.append(sign*(u*a[2]+v*b[2]+(1-u-v)*c[2]))
    return (max(hits) if outer else min(hits)) if hits else None


class DetailSeatingTests(unittest.TestCase):
    def test_screw_caps_are_rigid_planes_instead_of_draped_grip_surfaces(self):
        doc, data = animated()
        nodes = {n['name']: n for n in doc['nodes']}
        for sign in (-1, 1):
            for suffix in (272, 625):
                name = f'Grip_screw_{sign}_{suffix}'
                head = nodes[name]
                primitive = doc['meshes'][head['mesh']]['primitives'][0]
                pts = values(doc, data, primitive['attributes']['POSITION'])
                cx, cy = [(min(p[k] for p in pts)+max(p[k] for p in pts))/2 for k in (0, 1)]
                # Probe away from the slot, and fit a local plane on the cap.
                y0 = cy+.005
                h = surface(doc, data, head, cx, y0, sign)
                dx = (surface(doc, data, head, cx+.0002, y0, sign)-h)/.0002
                dy = (surface(doc, data, head, cx, y0+.0002, sign)-h)/.0002
                for i in range(32):
                    x = cx+.014*math.cos(i*math.tau/32)
                    y = cy+.014*math.sin(i*math.tau/32)
                    if abs(y-cy) < .003:
                        continue
                    actual = surface(doc, data, head, x, y, sign)
                    self.assertIsNotNone(actual, f'{name}: incomplete round cap')
                    self.assertAlmostEqual(actual, h+dx*(x-cx)+dy*(y-y0), delta=.00003,
                                           msg=f'{name}: screw head bends with the grip into a teardrop')

    def assert_seated(self, doc, data, name, supports, sign):
        nodes = {n['name']: n for n in doc['nodes']}
        tested = 0
        contact = 0
        bevel = .002 if name.startswith(('Takedown_lever_', 'Slide_catch_', 'Safety_paddle_')) else 0
        for primitive in doc['meshes'][nodes[name]['mesh']]['primitives']:
            points = values(doc, data, primitive['attributes']['POSITION'])
            normals = values(doc, data, primitive['attributes']['NORMAL'])
            for p, n in zip(points, normals):
                # Source controls contain a few reversed normals on beveled
                # triangles. Identify the geometric inner face by rays, not
                # by a shading normal that may label the outer face as inner.
                back = surface(doc, data, nodes[name], p[0], p[1], sign, outer=False)
                if back is None or abs(sign*p[2]-back) > .00003 or sign*n[2] > -.94:
                    continue
                heights = [h for target in supports if (h := surface(doc, data, nodes[target], p[0], p[1], sign)) is not None]
                self.assertTrue(heights, f'{name}: backing footprint extends beyond its support at {p[:2]}')
                gap = sign*p[2]-max(heights)
                # The outer chamfer intentionally rises from the seated cap.
                # Do not mistake that shallow edge relief for the whole cap
                # floating; still require several genuine contact vertices.
                self.assertLessEqual(gap, bevel+.0005, f'{name}: floats above {supports}, gap={gap:.6f}')
                self.assertGreaterEqual(gap, -.0007, f'{name}: buried in support, gap={gap:.6f}')
                if abs(gap) < .0005:
                    contact += 1
                tested += 1
        self.assertGreater(tested, 2, f'{name}: no actual seating-face verification')
        self.assertGreater(contact, 2, f'{name}: entire cap floats; no real support contact')

    def test_screw_slots_span_the_head_and_are_recessed(self):
        doc, data = animated()
        nodes = {n['name']: n for n in doc['nodes']}
        for sign in (-1, 1):
            for suffix in (272, 625):
                head = nodes[f'Grip_screw_{sign}_{suffix}']
                slot = nodes[f'Screw_slot_{sign}_{suffix}']
                primitive = doc['meshes'][slot['mesh']]['primitives'][0]
                pts = values(doc, data, primitive['attributes']['POSITION'])
                cx, cy = [(min(p[k] for p in pts)+max(p[k] for p in pts))/2 for k in (0, 1)]
                self.assertGreater(max(p[0] for p in pts)-min(p[0] for p in pts), .035,
                                   'Slot is only a short painted bar, not a full-width groove')
                upper = surface(doc, data, head, cx, cy+.005, sign)
                lower = surface(doc, data, head, cx, cy-.005, sign)
                cap_plane = (upper+lower)/2
                dark_floor = surface(doc, data, slot, cx, cy, sign)
                self.assertIsNotNone(dark_floor)
                self.assertGreater(cap_plane-dark_floor, .0003, 'Slot sits on top instead of inside the cap')

    def test_grip_screws_and_slots_have_no_air_gap(self):
        doc, data = animated()
        for sign in (-1, 1):
            for y in (272, 625):
                recess = f'Grip_screw_recess_{sign}_{y}'
                screw = f'Grip_screw_{sign}_{y}'
                slot = f'Screw_slot_{sign}_{y}'
                with self.subTest(sign=sign, y=y):
                    self.assert_seated(doc, data, recess, [f'Domed_checkered_grip_{sign}'], sign)
                    self.assert_seated(doc, data, screw, [recess], sign)
                    self.assert_seated(doc, data, slot, [screw], sign)

    def test_fixed_controls_and_pins_have_support(self):
        doc, data = animated()
        for sign in (-1, 1):
            for family, supports in [('Takedown_lever', ['Sculpted_frame_and_backstrap']),
                                     ('Takedown_pivot', [f'Takedown_lever_{sign}', 'Sculpted_frame_and_backstrap']),
                                     ('Slide_catch', ['Sculpted_frame_and_backstrap']),
                                     ('Frame_pin', ['Sculpted_frame_and_backstrap'])]:
                with self.subTest(family=family, sign=sign):
                    self.assert_seated(doc, data, f'{family}_{sign}', supports, sign)

    def test_screw_stripe_centre_is_not_hidden_inside_the_head(self):
        doc, data = animated()
        nodes = {n['name']: n for n in doc['nodes']}
        for sign in (-1, 1):
            for y, x, height in ((272, .295, .087), (625, .394, -.245)):
                stripe = surface(doc, data, nodes[f'Screw_slot_{sign}_{y}'], x, height, sign)
                head = surface(doc, data, nodes[f'Grip_screw_{sign}_{y}'], x, height, sign)
                self.assertIsNotNone(stripe)
                self.assertIsNotNone(head)
                self.assertGreater(stripe-head, .00001, 'Stripe ends fit but its centre is buried')
                self.assertLess(stripe-head, .002, 'Stripe is floating above the screw head')

    def test_release_button_is_low_and_does_not_straddle_the_grip(self):
        doc, data = animated()
        nodes = {n['name']: n for n in doc['nodes']}
        for sign in (-1, 1):
            for family in ('Magazine_release', 'Magazine_release_inner'):
                primitive = doc['meshes'][nodes[f'{family}_{sign}']['mesh']]['primitives'][0]
                points = values(doc, data, primitive['attributes']['POSITION'])
                self.assertLess(max(sign*p[2] for p in points), .0565, 'Button became a projecting stalk')
                for x, y, z in points:
                    self.assertIsNone(surface(doc, data, nodes[f'Grip_border_{sign}'], x, y, sign), 'Button overlaps grip bevel')
            self.assert_seated(doc, data, f'Magazine_release_{sign}', ['Sculpted_frame_and_backstrap'], sign)
            self.assert_seated(doc, data, f'Magazine_release_inner_{sign}', [f'Magazine_release_{sign}'], sign)

    def test_upper_screw_has_shallow_relief_above_the_grip(self):
        doc, data = animated()
        nodes = {n['name']: n for n in doc['nodes']}
        for sign in (-1, 1):
            for family in ('Grip_screw_recess', 'Grip_screw'):
                p = doc['meshes'][nodes[f'{family}_{sign}_272']['mesh']]['primitives'][0]
                for x, y, z in values(doc, data, p['attributes']['POSITION']):
                    height = surface(doc, data, nodes[f'Domed_checkered_grip_{sign}'], x, y, sign)
                    self.assertIsNotNone(height)
                    self.assertLess(sign*z-height, .003, 'Screw/rim too proud of the grip surface')

    def test_shallow_screw_face_interiors_are_not_cut_by_grip(self):
        doc, data = animated()
        nodes = {n['name']: n for n in doc['nodes']}
        for sign in (-1, 1):
            p = doc['meshes'][nodes[f'Grip_screw_{sign}_272']['mesh']]['primitives'][0]
            pts = values(doc, data, p['attributes']['POSITION'])
            normals = values(doc, data, p['attributes']['NORMAL'])
            ids = [v[0] for v in values(doc, data, p['indices'])]
            tested = 0
            for i in range(0, len(ids), 3):
                tri = ids[i:i+3]
                if not all(sign*normals[j][2] > .90 for j in tri):
                    continue
                x, y, z = [sum(pts[j][k] for j in tri)/3 for k in range(3)]
                support = surface(doc, data, nodes[f'Domed_checkered_grip_{sign}'], x, y, sign)
                self.assertIsNotNone(support)
                self.assertGreater(sign*z-support, 0, 'Head corners fit but grip cuts through face interior')
                tested += 1
            self.assertGreater(tested, 10)

    def test_medallions_and_slide_markers_are_seated(self):
        doc, data = animated()
        for sign in (-1, 1):
            pairs = [('Medallion_border', [f'Domed_checkered_grip_{sign}']),
                     ('Medallion_face', [f'Medallion_border_{sign}']),
                     ('Safety_pivot', [f'Open_top_slide_side_{sign}']),
                     ('Safety_paddle', [f'Safety_pivot_{sign}', f'Open_top_slide_side_{sign}']),
                     ('Red_safety_dot', [f'Open_top_slide_side_{sign}']),
                     ('Rear_slide_pin', [f'Open_top_slide_side_{sign}'])]
            for family, supports in pairs:
                with self.subTest(family=family, sign=sign):
                    self.assert_seated(doc, data, f'{family}_{sign}', supports, sign)


if __name__ == '__main__':
    unittest.main()
