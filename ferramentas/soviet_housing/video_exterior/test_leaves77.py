"""Exported leaf-surface checks77, not botanical/physical/user acceptance."""
from pathlib import Path
import hashlib,json,runpy,sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-housing-video-exterior/review-65'
OUT=BASE/'visible-leaves77'
RED='--baseline' in sys.argv
prior=runpy.run_path(str(Path(__file__).with_name('test_fidelity65.py')),run_name='leaf77_helpers')
h=prior['h'];records=prior['records']
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


class Leaves77(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for c in ('conservado','envelhecido'):
            name='bloco_baixo_video_'+c+'.glb';before=BASE/'roof-finish75/candidate'/name
            a=h.Audit(before if RED else OUT/'candidate'/name);b=h.Audit(before)
            for obj in (a,b):
                report=obj.run()
                if report['errors']:raise AssertionError(report['errors'])
            cls.items.append((c,a,b))

    def test_actual_leaf_inventory_fold_contact_and_bounds(self):
        c,a,b=self.items[1]
        roles={'visible_leaf77_tone_'+str(i) for i in range(5)}
        leaves=h.geometry(a,roles)
        self.assertEqual(len(leaves),160)
        parts=[p for p in a.doc['nodes'][0]['extras']['components'] if p['name'].startswith('visible_leaf77_')]
        self.assertEqual(len(parts),20)
        roof=h.geometry(a,{'primary_canopy_top_finish75'})
        from collections import Counter
        expected=Counter()
        for p in parts:
            vertices=p['vertices']
            for j in range(0,len(vertices),3):
                expected[tuple(tuple(float(np.float32(v)) for v in point) for point in vertices[j:j+3])]+=1
        actual=Counter(tuple(tuple(v for v in point) for point in tri) for tri in leaves)
        self.assertEqual(actual,expected)
        for p in parts:
            unique=sorted(set(tuple(v) for v in p['vertices']))
            self.assertEqual(len(unique),9)
            offsets=[]
            for x,y,z in unique:
                self.assertTrue(5.91<x<9.09 and 4.54<z<6.04)
                hit=h.ray((x,3.8,z),(0,-1,0),roof)
                self.assertTrue(hit)
                gap=y-(3.8-hit[0]);self.assertGreaterEqual(gap,-1e-6);self.assertLess(gap,.003)
                offsets.append(gap)
            self.assertGreaterEqual(sum(abs(v)<1e-6 for v in offsets),2)
            self.assertGreater(max(offsets),.001)
        self.assertTrue(h.audit_tangent_basis(a)['passed'])
        self.assertEqual(a.stats['degenerate_triangles'],0)

    def test_only_added_leaf_corner_records_and_no_previous_changes(self):
        for c,a,b in self.items:
            old,new=records(b),records(a)
            self.assertFalse(old-new)
            added=new-old
            self.assertEqual(sum(added.values()),160 if c=='envelhecido' else 0)
            for role,corners in added:
                self.assertTrue(role.startswith('visible_leaf77_tone_'))
                for corner in corners:
                    x,y,z=dict(corner)['POSITION'];self.assertTrue(5.91<x<9.09 and 3.17<y<3.40 and 4.54<z<6.04)
            oldparts=b.doc['nodes'][0]['extras']['components'];newparts=a.doc['nodes'][0]['extras']['components']
            self.assertEqual(newparts[:len(oldparts)],oldparts)
            self.assertEqual(a.doc['materials'][:len(b.doc['materials'])],b.doc['materials'])
            self.assertEqual(a.doc['textures'],b.doc['textures']);self.assertEqual(a.doc['samplers'],b.doc['samplers'])
            self.assertEqual(len(a.doc['images']),34)
            for i in range(34):self.assertEqual(bytes(a.view(a.doc['images'][i]['bufferView'])[0]),bytes(b.view(b.doc['images'][i]['bufferView'])[0]))
        self.assertEqual(sha(self.items[0][1].path),sha(self.items[0][2].path),'Conserved copy must be byte-identical75')

    def test_protected_sources_models_and_stop(self):
        claim=json.loads((OUT/'claim.json').read_text())
        for row in claim['before75_models']:self.assertEqual(sha(row['path']),row['sha256'])
        self.assertEqual(sha(claim['reference_picks']),claim['reference_picks_sha256'])
        prior=json.loads((BASE/'roof-finish75/delivery75.json').read_text())
        for rel,digest in prior['sources'].items():self.assertEqual(sha(ROOT/rel),digest)
        canonical=json.loads((BASE.parent/'review-64/final-review-64.json').read_text())
        for row in canonical['records']:self.assertEqual(sha(row['model']),row['model_sha256'])
        for path,digest in canonical['protected_models'].items():self.assertEqual(sha(path),digest)
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),claim['STOP_sha256'])


if __name__=='__main__':
    suite=unittest.TestSuite([Leaves77('test_actual_leaf_inventory_fold_contact_and_bounds')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(Leaves77)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
