"""Surface crossing regression for the cosmetic hammer and moving rear shell."""
import math
import unittest

from test_m9_animation_assets import animated, tracks
from test_m9_assets import values


def sample(track, stamp):
    times, rows = track
    for i in range(1, len(times)):
        if stamp <= times[i][0] + 1e-8:
            t = (stamp - times[i-1][0]) / (times[i][0] - times[i-1][0])
            if len(rows[i]) == 4:
                a, b = rows[i-1], rows[i]
                cosine = sum(x*y for x, y in zip(a, b))
                if cosine < 0:
                    b = tuple(-v for v in b); cosine = -cosine
                if cosine < .9995:
                    angle = math.acos(min(1, cosine))
                    return tuple((math.sin((1-t)*angle)*x+math.sin(t*angle)*y)/math.sin(angle) for x, y in zip(a, b))
            return tuple(a + (b-a)*t for a, b in zip(rows[i-1], rows[i]))
    return rows[-1]


def triangles(doc, data, node):
    for p in doc['meshes'][node['mesh']]['primitives']:
        pts = values(doc, data, p['attributes']['POSITION'])
        ids = [v[0] for v in values(doc, data, p['indices'])]
        for i in range(0, len(ids), 3):
            yield tuple(pts[j] for j in ids[i:i+3])


def sub(a, b):
    return tuple(x-y for x, y in zip(a, b))


def cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def crosses(a, b):
    # Strict segment/triangle intersections exclude shared/touching edges.
    for edges, face in ((a, b), (b, a)):
        e1, e2 = sub(face[1], face[0]), sub(face[2], face[0])
        for p, q in zip(edges, edges[1:]+edges[:1]):
            direction = sub(q, p)
            h = cross(direction, e2)
            det = dot(e1, h)
            if abs(det) < 1e-12:
                continue
            s = sub(p, face[0]); u = dot(s, h)/det
            if not 1e-6 < u < 1-1e-6:
                continue
            v = dot(direction, cross(s, e1))/det
            if v <= 1e-6 or u+v >= 1-1e-6:
                continue
            t = dot(e2, cross(s, e1))/det
            if 1e-6 < t < 1-1e-6:
                return True
    return False


def crossings(doc, data, clip, stamp, native_pose=None):
    nodes = {n['name']: n for n in doc['nodes']}
    t = tracks(doc, data, clip)
    q = sample(t['HammerPivot', 'rotation'], stamp)
    if native_pose:
        q = native_pose['hammer']
    angle = 2*math.atan2(q[2], q[3]); c, s = math.cos(angle), math.sin(angle)
    slide = sample(t['SlideModule', 'translation'], stamp)
    if native_pose:
        slide = native_pose['slide']
    origin = nodes['HammerPivot']['translation']
    moving = []
    for child in nodes['HammerPivot']['children']:
        node = doc['nodes'][child]
        offset = node.get('translation', (0, 0, 0))
        for tri in triangles(doc, data, node):
            world = []
            for vertex in tri:
                x, y, z = (vertex[k]+offset[k] for k in range(3))
                world.append((origin[0]+c*x-s*y, origin[1]+s*x+c*y, origin[2]+z))
            moving.append((node['name'], tuple(world)))
    targets = []
    descendants = []
    def collect(node):
        if 'mesh' in node:
            descendants.append(node)
        for child in node.get('children', []):
            collect(doc['nodes'][child])
    collect(nodes['SlideModule'])
    for node in descendants:
        name = node['name']
        for tri in triangles(doc, data, node):
            tri = tuple(tuple(p[k]+slide[k] for k in range(3)) for p in tri)
            if max(p[0] for p in tri) < .29:
                continue
            targets.append((name, tri, tuple(min(p[k] for p in tri) for k in range(3)), tuple(max(p[k] for p in tri) for k in range(3))))
    bad = set()
    for name, tri in moving:
        low = tuple(min(p[k] for p in tri) for k in range(3))
        high = tuple(max(p[k] for p in tri) for k in range(3))
        for other, face, lo, hi in targets:
            if (name, other) in bad or any(low[k] > hi[k]+1e-7 or high[k] < lo[k]-1e-7 for k in range(3)):
                continue
            if crosses(tri, face):
                bad.add((name, other))
    return sorted(bad)


class HammerClearanceTests(unittest.TestCase):
    def test_hammer_does_not_cross_rear_panel_during_rack(self):
        doc, data = animated()
        bad = []
        for tick in range(51):
            stamp = 1.25*tick/50
            pairs = crossings(doc, data, 'rack', stamp)
            if pairs:
                bad.append((round(stamp, 4), pairs))
        self.assertEqual(len(bad), 0, f'Hammer surfaces cross the rear shell: {bad[:8]}')

    def test_hammer_clearance_in_other_slide_actions(self):
        doc, data = animated()
        bad = []
        schedules = [('slide_release', [.8*i/32 for i in range(33)]),
                     ('reload', [2.05+.60*i/36 for i in range(37)]),
                     ('fire', [.20*i/40 for i in range(41)]),
                     ('last_shot', [.20*i/40 for i in range(41)]+[1.34])]
        for clip, stamps in schedules:
            for stamp in stamps:
                pairs = crossings(doc, data, clip, stamp)
                if pairs:
                    bad.append((clip, round(stamp, 4), pairs))
        self.assertEqual(len(bad), 0, f'Related actions cross the shell: {bad[:8]}')


if __name__ == '__main__':
    unittest.main()
