"""Review10 staged GLBs: finite exported-triangle checks, not a renderer test.

Run: python -B ferramentas/soviet_housing/video_exterior/test_independent10.py
No previous-review input may stand in for either candidate. The additional
openings are above the existing central-window center by 1.25 m.
"""
import hashlib, importlib.util, io, sys, unittest
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
ROUND = ROOT / 'output/soviet-housing-video-exterior/review-10'
MODELS = ROUND / 'candidate'

def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(filename))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

old = load('independent_review09', 'test_fidelity09.py')
h = old.helper
# setUpClass must be explicitly replaced: its original global is review09.
class CandidateChecks(old.Fidelity09):
    @classmethod
    def setUpClass(cls):
        cls.items = []
        for condition in ('conservado', 'envelhecido'):
            path = MODELS / ('bloco_baixo_video_' + condition + '.glb')
            if not path.is_file():
                raise FileNotFoundError('Required review10 candidate missing: ' + str(path))
            a = h.Audit(path)
            report = a.run()
            if report['errors']:
                raise AssertionError(report['errors'])
            print('CANDIDATE', path, 'sha256', hashlib.sha256(path.read_bytes()).hexdigest(), flush=True)
            cls.items.append((condition, a, report))

    def test_added_wall_apertures_and_f4_baseline(self):
        # Sample inside and immediately outside the intended rectangles. Small
        # 0.035 m margin avoids numerically ambiguous exact border intersections.
        for condition, a, _ in self.items:
            wall = h.geometry(a, {'exposed_aggregate_facade'})
            self.assertTrue(wall)
            for bay, x, width, height in ((10, 4.70, 1.45, 1.25), (12, 9.75, .96, 1.18)):
                for f in range(4):
                    y = .55 + f*2.7 + 1.475 + 1.25
                    for dx, dy, clear in ((0,0,True),(-width/2+.035,0,True),(width/2-.035,0,True),(0,-height/2+.035,True),(0,height/2-.035,True),(-width/2-.035,0,False),(width/2+.035,0,False),(0,-height/2-.035,False),(0,height/2+.035,False)):
                        hits = [t for t in h.ray((x+dx,y+dy,4.70),(0,0,-1),wall) if t < .62]
                        self.assertEqual(not bool(hits), clear, (condition,bay,f,dx,dy))
                # Sample the top infill inside the building envelope, from its
                # start at 12.60 m to the roofline at 14.05 m. The hypothetical
                # fifth opening's center is above the roof and cannot be sampled.
                for dx in (-width*.4,0,width*.4):
                    for y in (12.70, 13.30, 13.95):
                        now = [t for t in h.ray((x+dx,y,4.70),(0,0,-1),wall) if t < .62]
                        self.assertTrue(now,(condition,bay,'f4 infill',dx,y))

    def test_equipment_case_has_actual_support(self):
        # The case and its supports were raised together by 1.33 m.
        for condition, a, _ in self.items:
            case = h.geometry(a, {'external_equipment_painted_case'})
            steel = h.geometry(a, {'galvanized_steel'})
            for side in (-1, 1):
                x = 4.5 + side * .28
                bottom = h.ray((x, 3.295 + 1.33, 4.75), (0, 1, 0), case)
                foot = h.ray((x, 3.32 + 1.33, 4.75), (0, -1, 0), steel)
                self.assertTrue(bottom, (condition, side, 'case bottom'))
                self.assertTrue(foot, (condition, side, 'support'))
                self.assertAlmostEqual(3.295 + 1.33 + bottom[0], 3.31 + 1.33, places=4)
                self.assertAlmostEqual(3.32 + 1.33 - foot[0], 3.31 + 1.33, places=4)
            lamp = next(m for m in a.doc['materials'] if m['name'] == 'entrance_lamp_warm_diffuser')
            self.assertGreater(sum(lamp['emissiveFactor']), 3)

    def test_full_texture_decode_and_tangent_basis(self):
        for condition, a, report in self.items:
            self.assertEqual(a.stats['degenerate_triangles'], 0, condition)
            self.assertEqual(len(a.doc['images']), 30, condition)
            for i, image in enumerate(a.doc['images']):
                with Image.open(io.BytesIO(bytes(a.view(image['bufferView'])[0]))) as im:
                    im.load()
                    self.assertGreater(im.width * im.height, 0, (condition,i))
            tangents = h.audit_tangent_basis(a)
            self.assertTrue(tangents['passed'], (condition,tangents))
            print('AUDIT', condition, 'images decoded',len(a.doc['images']),'tangents',tangents,flush=True)

# Only reusable checks whose preconditions remain valid; excluded are obsolete
# previous-revision shape, window, render, and baseline-change expectations.
INHERITED = ('test_sheet_panels_and_canopy_contact',
             'test_steps_ground_and_sill_contact',
             'test_equipment_case_has_actual_support',
             'test_primary_leaf_brown_and_no_raised_rectangular_chips',
             'test_open_leaf_real_triangle_pose_and_clear_side')

def suite():
    names = ('test_added_wall_apertures_and_f4_baseline',
             'test_full_texture_decode_and_tangent_basis') + INHERITED
    tests = [CandidateChecks(name) for name in names]
    # Each external class resolves MODELS in its own defining module.
    for module, cls in ((old.windows,old.windows.Windows09),
                        (old.old.old.old.balcony,old.old.old.old.balcony.Balcony06),
                        (old.old.pose,old.old.pose.Pose08)):
        module.MODELS = MODELS
        tests.extend(unittest.TestLoader().loadTestsFromTestCase(cls))
    return unittest.TestSuite(tests)

if __name__ == '__main__':
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite()).wasSuccessful())
