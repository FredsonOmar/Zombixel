#!/usr/bin/env python3
"""Offline GLB checks in author coordinates (x width, y length, z up).

Usage: python ferramentas/boat_launch_slipway/test_assets.py --model path.glb
Outputs JSON to stdout; exits 0 on pass, 1 on failed checks, 2 on input error.
Finite surface samples are not an engineering, collision or visual certification.
"""
import argparse
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import sys
import unicodedata
import unittest

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location('slipway_independent_geometry', ROOT / 'ferramentas/industrial_gantry_crane/validation.py')
geometry = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(geometry)


def normalized(name):
    return ''.join(c for c in unicodedata.normalize('NFKD', name.casefold()) if not unicodedata.combining(c))


def select(items, words):
    return [(name, obj) for name, obj in items.items() if any(word in normalized(name) for word in words)]


def height(triangles, x, y, start=5.0):
    # The shared ray routine returns the first hit, not the nearest; search each
    # triangle independently so triangle order cannot select a lower surface.
    hits = [geometry.ray((x, y, start), (0, 0, -1), [tri]) for tri in triangles]
    hits = [t for t in hits if t is not None]
    return start - min(hits) if hits else None


def triangles(group):
    return [tri for _, obj in group for tri in obj['triangles']]


def supported(upper, lower, tolerance=0.035):
    """Sample five points inside upper's footprint against lower triangles."""
    lo, hi = upper['lo'], upper['hi']
    for fx, fy in ((.5,.5),(.3,.3),(.3,.7),(.7,.3),(.7,.7)):
        x = lo[0] + (hi[0]-lo[0])*fx
        y = lo[1] + (hi[1]-lo[1])*fy
        surface = height(lower, x, y, start=lo[2]+tolerance)
        if surface is None or abs(surface-lo[2]) > tolerance:
            return False
    return True


class SlipwayChecks(unittest.TestCase):
    model = None
    reader = None
    items = None

    @classmethod
    def setUpClass(cls):
        cls.reader, cls.items = geometry.extract(cls.model)

    def groups(self):
        # Semantic mesh names are part of the producer/validator contract.
        deck = select(self.items, ('deck', 'rampa', 'ramp', 'laje'))
        deck = [(n, o) for n, o in deck if not any(w in normalized(n) for w in ('curb','guia','meio fio','bollard','cabe', 'groove','sulco','pad','base'))]
        curbs = select(self.items, ('curb', 'guia', 'meio fio', 'mureta'))
        pads = select(self.items, ('pad', 'pedestal', 'sapata', 'plataforma'))
        bollards = select(self.items, ('bollard', 'cabe', 'amarracao', 'amarre'))
        grooves = select(self.items, ('groove', 'sulco', 'friso', 'ranhura', 'antiderrap'))
        return deck, curbs, pads, bollards, grooves

    def test_resource_integrity(self):
        result = geometry.audit.Audit(self.model).run()
        self.assertEqual(result['errors'], [], result['errors'])
        self.assertGreater(result['metrics']['triangles'], 0)
        self.assertEqual(result['metrics']['degenerate_triangles'], 0)

    def test_claim(self):
        claim = json.loads((HERE / 'ownership.json').read_text(encoding='utf-8'))
        self.assertEqual(claim['asset_id'], 'boat_launch_slipway')
        self.assertTrue(claim.get('owner'))
        self.assertEqual(claim.get('owner'), 'bus-guardhouse-dock-gantry-continuous')
        self.assertIn(claim['status'], ('reserved', 'delivered_pending_visual_review'))

    def test_components(self):
        deck, curbs, pads, bollards, grooves = self.groups()
        for label, group, count in (('deck',deck,1),('curbs',curbs,2),('pads',pads,2),('bollards',bollards,2)):
            self.assertGreaterEqual(len(group), count, (label, [n for n, _ in group]))
        self.assertEqual(len(bollards), 2, 'expected two cosmetic bollards')
        self.assertEqual(len(pads), 2, 'expected two upper pads')

    def test_deck_surface_and_extent(self):
        deck, _, _, _, _ = self.groups()
        self.assertTrue(deck, 'no semantically named deck')
        tris = triangles(deck)
        lo = [min(obj['lo'][i] for _, obj in deck) for i in range(3)]
        hi = [max(obj['hi'][i] for _, obj in deck) for i in range(3)]
        for actual, expected in ((lo[0],-2),(hi[0],2),(lo[1],-4),(hi[1],4)):
            self.assertAlmostEqual(actual, expected, delta=.12)
        # 35 independent vertical rays; tolerance permits shallow groove detail.
        for y in (-3.6,-2.4,-1.2,0,1.2,2.4,3.6):
            for x in (-1.5,-.75,0,.75,1.5):
                z = height(tris, x, y)
                self.assertIsNotNone(z, (x,y))
                self.assertAlmostEqual(z, .7+.125*y, delta=.045, msg=str((x,y,z)))

    def test_transverse_grooves(self):
        deck, _, _, _, _ = self.groups()
        all_tris = triangles(list(self.items.items()))
        for i in range(1,25):
            y=-4+i*8/25
            for x in (-1.1,-.75,0,.75,1.1):
                z=height(all_tris,x,y)
                self.assertIsNotNone(z)
                self.assertAlmostEqual(z,.7+.125*y-.025,delta=.004)
                for dy in (-.07,.07):
                    zz=height(all_tris,x,y+dy)
                    self.assertAlmostEqual(zz,.7+.125*(y+dy),delta=.004)

    def test_curbs_follow_slope(self):
        _, curbs, _, _, _ = self.groups()
        self.assertGreaterEqual(len(curbs), 2)
        for side in (-1, 1):
            selected = [(n,o) for n,o in curbs if side*(o['lo'][0]+o['hi'][0])/2 > 1.5]
            self.assertTrue(selected, f'missing curb side {side}')
            tris = triangles(selected)
            center = sum((o['lo'][0]+o['hi'][0])/2 for _,o in selected)/len(selected)
            self.assertAlmostEqual(center, side*1.9, delta=.2)
            for y in (-3.5,-2,0,2,3.5):
                z = height(tris, center, y)
                self.assertIsNotNone(z, (side,y))
                self.assertGreater(z, .7+.125*y+.01, (side,y,z))
                self.assertLess(z, .7+.125*y+.6, (side,y,z))

    def test_upper_pad_and_bollard_support(self):
        deck, _, pads, bollards, _ = self.groups()
        self.assertEqual(len(pads), 2)
        self.assertEqual(len(bollards), 2)
        lower = triangles(deck)
        for name, pad in pads:
            self.assertAlmostEqual((pad['lo'][1]+pad['hi'][1])/2, 3.5, delta=.65, msg=name)
            self.assertTrue(supported(pad, lower, .09), f'{name} unsupported by deck')
        for name, bollard in bollards:
            matches = [(n,p) for n,p in pads if supported(bollard, p['triangles'], .04)]
            self.assertEqual(len(matches), 1, f'{name} must contact exactly one pad')

    def test_strict_solids_profile_seating_and_passage(self):
        spec = importlib.util.spec_from_file_location('slipway_profile_seating', HERE/'test_seating.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        result = module.run(self.model)
        self.assertTrue(result['passed'], result['errors'])
        self.assertEqual(result['sha256'], hashlib.sha256(self.model.read_bytes()).hexdigest())


class ObserverControls(unittest.TestCase):
    def test_nearest_and_missing_support(self):
        def plane(z):
            return [((-1,-1,z),(1,-1,z),(1,1,z)),((-1,-1,z),(1,1,z),(-1,1,z))]
        self.assertAlmostEqual(height(plane(0)+plane(1), 0, 0), 1)
        upper = {'lo':[-.2,-.2,1], 'hi':[.2,.2,1.2]}
        self.assertTrue(supported(upper, plane(1)))
        self.assertFalse(supported(upper, []))
        self.assertFalse(supported(upper, plane(.9)))
        displaced = {'lo':[1.5,-.2,1], 'hi':[1.9,.2,1.2]}
        self.assertFalse(supported(displaced, plane(1)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', type=Path, help='GLB candidate to inspect')
    parser.add_argument('--self-test', action='store_true', help='run observer controls only')
    args = parser.parse_args()
    if not args.self_test and not args.model:
        parser.error('--model is required unless --self-test is selected')
    report = {'model': str(args.model) if args.model else None, 'scope': 'offline finite geometric samples; not engine, visual, collision or engineering approval'}
    try:
        if not args.self_test:
            SlipwayChecks.model = args.model.resolve()
            report['sha256'] = hashlib.sha256(args.model.read_bytes()).hexdigest()
        suite = unittest.TestSuite()
        suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(ObserverControls))
        if not args.self_test:
            suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(SlipwayChecks))
        result = unittest.TestResult()
        suite.run(result)
        report.update(passed=result.wasSuccessful(), tests=result.testsRun, measurements={'grooves':24,'deck_slope_vertical_per_y':0.125,'offset_convention':'vertical z'}, status='pass' if result.wasSuccessful() else 'fail', tests_run=result.testsRun,
                      failures=[{'test':str(t), 'detail':s} for t,s in result.failures],
                      errors=[{'test':str(t), 'detail':s} for t,s in result.errors])
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if result.wasSuccessful() else 1
    except (OSError, ValueError) as exc:
        report.update(passed=False,tests=0,measurements={},errors=[str(exc)],status='error', error=str(exc))
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 1


if __name__ == '__main__':
    sys.exit(main())
