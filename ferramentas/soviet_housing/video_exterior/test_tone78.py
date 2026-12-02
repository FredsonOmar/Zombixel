"""Exact JSON/BIN scope tests for top material-factor78; not visual approval."""
from pathlib import Path
import copy,hashlib,json,runpy,sys,unittest
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-housing-video-exterior/review-65'
OUT=BASE/'roof-tone78'
RED='--baseline' in sys.argv
helper=runpy.run_path(str(Path(__file__).with_name('build_tone78.py')),run_name='tone78_reader')
read_glb=helper['read_glb']
prior=runpy.run_path(str(Path(__file__).with_name('test_fidelity65.py')),run_name='tone78_checks')
h=prior['h']
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


class Tone78(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.claim=json.loads((OUT/'claim.json').read_text())
        cls.items=[]
        for row in cls.claim['before77_models']:
            path=Path(row['path']) if RED else OUT/'candidate'/Path(row['path']).name
            doc,tail=read_glb(path);old,oldtail=read_glb(row['path'])
            cls.items.append((path,doc,tail,old,oldtail))

    def test_selected_factor_and_every_other_json_bin_exact(self):
        for path,doc,tail,old,oldtail in self.items:
            new=copy.deepcopy(doc)
            matches=[m for m in new['materials'] if m['name']=='primary_canopy_top_finish75']
            self.assertEqual(len(matches),1)
            self.assertEqual(matches[0]['pbrMetallicRoughness']['baseColorFactor'],[1,.90,.72,1])
            matches[0]['pbrMetallicRoughness']['baseColorFactor']=[1,1,1,1]
            self.assertEqual(new,old)
            self.assertEqual(tail,oldtail)
            primitive_counts=[]
            slot=next(i for i,m in enumerate(doc['materials']) if m['name']=='primary_canopy_top_finish75')
            for mesh in doc['meshes']:
                for primitive in mesh['primitives']:
                    if primitive['material']==slot:
                        primitive_counts.append(doc['accessors'][primitive['indices']]['count']//3)
            self.assertEqual(sum(primitive_counts),4)

    def test_real_parser_and_tangents(self):
        for path,doc,tail,old,oldtail in self.items:
            audit=h.Audit(path);result=audit.run()
            self.assertFalse(result['errors'])
            self.assertTrue(h.audit_tangent_basis(audit)['passed'])
            self.assertEqual(len(doc['images']),34)
            self.assertEqual(audit.stats['degenerate_triangles'],0)

    def test_guard_negative_controls_and_preservation(self):
        for row in self.claim['before77_models']:self.assertEqual(sha(row['path']),row['sha256'])
        for path,doc,tail,old,oldtail in self.items:
            broken=copy.deepcopy(old)
            next(m for m in broken['materials'] if m['name']=='primary_canopy_top_finish75')['pbrMetallicRoughness']['baseColorFactor']=[.4,.4,.4,1]
            with self.assertRaises(AssertionError):helper['changed_doc'](broken)
        prior=json.loads((BASE/'visible-leaves77/delivery77.json').read_text())
        for rel,digest in prior['sources'].items():self.assertEqual(sha(ROOT/rel),digest)
        canonical=json.loads((BASE.parent/'review-64/final-review-64.json').read_text())
        for row in canonical['records']:self.assertEqual(sha(row['model']),row['model_sha256'])
        for path,digest in canonical['protected_models'].items():self.assertEqual(sha(path),digest)
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),self.claim['STOP_sha256'])


if __name__=='__main__':
    suite=unittest.TestSuite([Tone78('test_selected_factor_and_every_other_json_bin_exact')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(Tone78)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
