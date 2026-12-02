"""Independent exported-triangle checks for staging65, not visual acceptance."""
from collections import Counter
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import unittest
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'output/soviet-housing-video-exterior/review-65'
BASE = OUT / 'baseline-review64'
BASELINE = '--baseline' in sys.argv
MODELS = BASE / 'assets/environment_3d/soviet_housing' if BASELINE else OUT / 'candidate'
saved = sys.argv[:]
try:
    sys.argv = [sys.argv[0]]
    spec = importlib.util.spec_from_file_location('checks65_prior', Path(__file__).with_name('test_independent10.py'))
    prior = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(prior)
finally:
    sys.argv = saved
h = prior.h
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def records(obj):
    result = Counter()
    for mesh in obj.doc['meshes']:
        for primitive in mesh['primitives']:
            role = obj.doc['materials'][primitive['material']]['name']
            attributes = {key: obj.accessor(index)[1] for key,index in primitive['attributes'].items()}
            ids = obj.accessor(primitive['indices'])[1]
            for i in range(0,len(ids),3):
                corners = tuple(tuple((key,tuple(attributes[key][ids[i+j][0]])) for key in sorted(attributes)) for j in range(3))
                result[role,corners] += 1
    return result


class Correction65(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = []
        for condition in ('conservado','envelhecido'):
            name = 'bloco_baixo_video_' + condition + '.glb'
            a,b = h.Audit(MODELS/name),h.Audit(BASE/'assets/environment_3d/soviet_housing'/name)
            for obj in (a,b):
                report = obj.run()
                if report['errors']:
                    raise AssertionError(report['errors'])
            cls.items.append((condition,a,b))
            print('INPUT65', condition, a.path, sha(a.path), flush=True)

    def test_two_recessed_triangle_wings_and_broad_centre(self):
        for condition,a,b in self.items:
            surfaces = h.geometry(a,{'exposed_concrete'})
            # Independently specified points inside each triangle, outside the
            # old narrow centre, and in the intentionally absent forward wings.
            for x,z in ((5.36,4.65),(5.76,5.10),(9.64,4.65),(9.24,5.10),(6.1,5.9),(8.95,5.9)):
                hits = h.ray((x,3.9,z),(0,-1,0),surfaces)
                self.assertTrue(hits,(condition,x,z))
                self.assertAlmostEqual(3.9-hits[0],3.13+.25*(z-4.05)/2.01,places=5)
            for x in (5.5,9.5):
                hits = [t for t in h.ray((x,3.9,5.9),(0,-1,0),surfaces) if t<1.0]
                self.assertFalse(hits,(condition,'forward wing must be absent',x))

    def test_old_low_horizontal_bar_absent_and_diagonal_trim_present(self):
        for condition,a,b in self.items:
            metal = h.geometry(a,{'weathered_roof_metal'})
            self.assertFalse([t for t in h.ray((6.2,3.075,6.2),(0,0,-1),metal) if t<.30])
            for x in (5.89,9.11):
                for z in (4.8,5.3,5.8):
                    hit=h.ray((x,3.9,z),(0,-1,0),metal)
                    self.assertTrue(hit)
                    self.assertAlmostEqual(3.9-hit[0],3.13+.25*(z-4.05)/2.01+.03,places=5)
            for start,end in (((5.20,4.50),(5.89,5.70)),((9.80,4.50),(9.11,5.70))):
                for t in (.2,.5,.8):
                    x,z=(start[i]+t*(end[i]-start[i]) for i in (0,1))
                    hit=h.ray((x,3.9,z),(0,-1,0),metal)
                    self.assertTrue(hit)
                    self.assertAlmostEqual(3.9-hit[0],3.13+.25*(z-4.05)/2.01+.03,places=5)

    def test_both_supports_contact_roof_base_fixed(self):
        for condition,a,b in self.items:
            panels=h.geometry(a,{'blue_green_entrance_metal'})
            roof=h.geometry(a,{'exposed_concrete'})
            for x in (6.23,8.58):
                for dx in (-.18,0,.18):
                    z=5.37
                    expected=3.02+.27*(z-4.05)/2.01
                    panel=h.ray((x+dx,3.6,z),(0,-1,0),panels)
                    underside=h.ray((x+dx,2.9,z),(0,1,0),roof)
                    self.assertTrue(panel);self.assertTrue(underside)
                    self.assertAlmostEqual(3.6-panel[0],expected,places=4)
                    self.assertAlmostEqual(2.9+underside[0],expected,places=4)
                    ground=h.ray((x+dx,-.1,z),(0,1,0),panels)
                    self.assertTrue(ground);self.assertAlmostEqual(-.1+ground[0],0,places=5)
            for role in ('primary_fixture_muted_unlit51','primary_entrance_brown_leaf','primary_headwall_bluegreen61'):
                self.assertEqual(h.shape(a,role),h.shape(b,role))

    def test_bounded_actual_corner_delta_and_preservation(self):
        for condition,a,b in self.items:
            old,new=records(b),records(a)
            removed,added=old-new,new-old
            self.assertTrue(removed);self.assertTrue(added)
            for role,corners in list(removed)+list(added):
                self.assertIn(role,{'exposed_concrete','weathered_roof_metal','blue_green_entrance_metal','galvanized_steel'})
                for corner in corners:
                    x,y,z=dict(corner)['POSITION']
                    if role=='galvanized_steel':
                        # The existing left panel top rail uses steel, unlike
                        # its painted sheet. Only that rail may follow the fit.
                        self.assertTrue(5.91<=x<=6.55 and 2.96<=y<=3.23 and 5.32<=z<=5.42,(role,x,y,z))
                    elif role=='blue_green_entrance_metal':
                        self.assertTrue(5.91<=x<=6.55 and -.001<=y<=3.23 and 4.49<=z<=5.41,(role,x,y,z))
                    else:
                        self.assertTrue(5.16<=x<=9.84 and 3.01<=y<=3.44 and 4.03<=z<=6.10,(role,x,y,z))
            self.assertEqual(a.stats['degenerate_triangles'],0)
            self.assertTrue(h.audit_tangent_basis(a)['passed'])
            print('DELTA65',condition,'removed',sum(removed.values()),'added',sum(added.values()),flush=True)

    def test_materials_images_and_reference_integrity(self):
        for condition,a,b in self.items:
            for key in ('materials','textures','samplers'):
                self.assertEqual(a.doc[key],b.doc[key])
            self.assertEqual(len(a.doc['images']),33)
            for i in range(33):
                payload=bytes(a.view(a.doc['images'][i]['bufferView'])[0])
                self.assertEqual(payload,bytes(b.view(b.doc['images'][i]['bufferView'])[0]))
                with Image.open(io.BytesIO(payload)) as image:image.load()
        claim=json.loads((OUT/'production-claim.json').read_text())
        for row in claim['references']:
            self.assertEqual(sha(row['path']),row['sha256'])
            with Image.open(row['path']) as image:image.load()

    def test_canonical64_and_baseline_remain_unchanged(self):
        report=json.loads((OUT.parent/'review-64/final-review-64.json').read_text())
        for row in report['records']:self.assertEqual(sha(row['model']),row['model_sha256'])
        for rel,digest in report['source_hashes'].items():self.assertEqual(sha(ROOT/rel),digest,rel)
        for path,digest in report['protected_models'].items():self.assertEqual(sha(path),digest)
        for row in json.loads((BASE/'snapshot.json').read_text()).values():self.assertEqual(sha(row['snapshot']),row['sha256'])
        claim=json.loads((OUT/'production-claim.json').read_text())
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),claim['STOP_sha256'])


if __name__=='__main__':
    suite=unittest.TestSuite([Correction65('test_two_recessed_triangle_wings_and_broad_centre')]) if BASELINE else unittest.defaultTestLoader.loadTestsFromTestCase(Correction65)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
