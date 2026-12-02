"""Review05 central-bay geometry test. Run: python test_windows05.py [--baseline].

Samples exported GLB triangles (not component extras). Floors 1..4 use zero-based
floor indices; bay 11 is x=7.5. This is an offline, finite-sampling check only.
"""
import hashlib
import os
import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location('video_geometry_helpers', Path(__file__).with_name('test_video.py'))
helper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helper)
BASELINE = '--baseline' in sys.argv
if BASELINE:
    sys.argv.remove('--baseline')
MODELS = (ROOT / 'output/soviet-housing-video-exterior/review-05/baseline-review04b/assets/environment_3d/soviet_housing' if BASELINE else ROOT / 'assets/environment_3d/soviet_housing')
if not BASELINE and os.environ.get('HOUSING05_OUT'):
    MODELS = Path(os.environ['HOUSING05_OUT'])
X = 7.5


def local_triangles(a, names, floor):
    y = .55 + floor * 2.7
    triangles = helper.geometry(a, names)
    return [t for t in triangles if max(p[0] for p in t) >= X-.65 and min(p[0] for p in t) <= X+.65 and max(p[1] for p in t) >= y+.60 and min(p[1] for p in t) <= y+2.35 and max(p[2] for p in t) >= 4.05 and min(p[2] for p in t) <= 4.40]


class CentralWindow05(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.models = []
        print('Input:', MODELS, flush=True)
        for condition in ('conservado', 'envelhecido'):
            path = MODELS / ('bloco_baixo_video_' + condition + '.glb')
            print(condition, 'sha256', hashlib.sha256(path.read_bytes()).hexdigest(), flush=True)
            a = helper.Audit(path)
            report = a.run()
            if report['errors']:
                raise AssertionError(report['errors'])
            # Existing geometry helper uses raw POSITION, so reject transforms
            # rather than silently sampling incorrect world-space coordinates.
            for n in a.doc['nodes']:
                if n.get('translation', [0,0,0]) != [0,0,0] or n.get('rotation', [0,0,0,1]) != [0,0,0,1] or n.get('scale', [1,1,1]) != [1,1,1] or 'matrix' in n:
                    raise AssertionError('non-identity node transform; world-space conversion required')
            cls.models.append((condition, a))

    def test_no_interior_horizontal_bars(self):
        # Dense vertical scan on both sides avoids the vertical mullion and
        # catches bars at arbitrary height, not just the former transom height.
        for condition, a in self.models:
            for floor in range(1, 5):
                geo = local_triangles(a, {'painted_frames', 'old_dark_window_frames', 'old_timber_frames'}, floor)
                base = .55 + floor*2.7
                for dx in (-.36, .30):
                    hits = [round(.75 + i*.01, 3) for i in range(146)
                            if helper.ray((X+dx, base+.75+i*.01, 4.4), (0,0,-1), geo)]
                    with self.subTest(condition=condition, floor=floor, dx=dx):
                        self.assertFalse(hits, f'interior frame at relative heights {hits}')

    def test_glazing_and_vertical_division_present(self):
        for condition, a in self.models:
            for floor in range(1, 5):
                base = .55 + floor*2.7
                glass = local_triangles(a, {'window_glazing', 'window_glazing_0', 'window_glazing_1', 'window_glazing_2','primary_window_glazing_0','primary_window_glazing_1'}, floor)
                frame = local_triangles(a, {'painted_frames', 'old_dark_window_frames', 'old_timber_frames'}, floor)
                for dy in (1.0, 1.5, 2.1):
                    with self.subTest(condition=condition, floor=floor, dy=dy):
                        for dx in (-.36, .30):
                            self.assertTrue(helper.ray((X+dx,base+dy,4.4),(0,0,-1),glass), 'missing glazing')
                        # Permit a shifted mullion, but require a real central bar.
                        self.assertTrue(any(helper.ray((X+dx,base+dy,4.4),(0,0,-1),frame) for dx in (-.25,-.20,-.15,-.10,-.05,0,.05,.10,.15,.20,.25)), 'missing vertical division')


if __name__ == '__main__':
    unittest.main(verbosity=2)
