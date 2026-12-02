"""Independent GLB field-only checks83; not physical illumination approval."""
from pathlib import Path
import copy,hashlib,json,runpy,struct,sys,unittest
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-housing-video-exterior/review-65'
OUT=BASE/'bulb-light83'
RED='--baseline' in sys.argv
prior=runpy.run_path(str(Path(__file__).with_name('test_fidelity65.py')),run_name='light83_checks')
h=prior['h'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def read(path):
    data=Path(path).read_bytes();assert struct.unpack_from('<III',data)==(0x46546c67,2,len(data))
    n,k=struct.unpack_from('<II',data,12);assert k==0x4e4f534a and n%4==0
    tail=data[20+n:];length,k=struct.unpack_from('<II',tail);assert k==0x004e4942 and len(tail)==length+8
    return json.loads(data[20:20+n]),tail


class Light83(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.claim=json.loads((OUT/'claim.json').read_text());cls.items=[]
        for row in cls.claim['before82_models']:
            p=Path(row['path']) if RED else OUT/'candidate'/Path(row['path']).name
            a,b=read(row['path']),read(p);cls.items.append((p,a,b))

    def test_strength_and_complete_remaining_json_bin_exact(self):
        for p,(old,oldbin),(doc,blob) in self.items:
            slots=[i for i,m in enumerate(doc['materials']) if m['name']=='primary_lamp81_bulb'];self.assertEqual(len(slots),1);slot=slots[0]
            self.assertEqual(doc['materials'][slot]['extensions']['KHR_materials_emissive_strength']['emissiveStrength'],90)
            normalized=copy.deepcopy(doc);normalized['materials'][slot]['extensions']['KHR_materials_emissive_strength']['emissiveStrength']=30
            self.assertEqual(normalized,old);self.assertEqual(blob,oldbin)
            users=[pr for mesh in doc['meshes'] for pr in mesh['primitives'] if pr['material']==slot]
            self.assertEqual(len(users),1);self.assertEqual(doc['accessors'][users[0]['indices']]['count']//3,1920)
            self.assertEqual(doc['materials'][slot]['emissiveFactor'],[1,.72,.38])

    def test_resources_and_negative_controls(self):
        helper=runpy.run_path(str(Path(__file__).with_name('build_light83.py')),run_name='light83_builder_guard')
        for p,(old,oldbin),(doc,blob) in self.items:
            audit=h.Audit(p);self.assertFalse(audit.run()['errors']);self.assertTrue(h.audit_tangent_basis(audit)['passed'])
            broken=copy.deepcopy(old);next(m for m in broken['materials'] if m['name']=='primary_lamp81_bulb')['extensions']['KHR_materials_emissive_strength']['emissiveStrength']=31
            with self.assertRaises(AssertionError):helper['changed'](broken)
            self.assertEqual(len(doc['images']),34)

    def test_old_models_sources_approval_and_stop(self):
        for row in self.claim['before82_models']:self.assertEqual(sha(row['path']),row['sha256'])
        self.assertEqual(sha(self.claim['previous_delivery']),self.claim['previous_delivery_sha256'])
        previous=json.loads(Path(self.claim['previous_delivery']).read_text())
        for path,digest in previous['sources'].items():self.assertEqual(sha(path),digest)
        self.assertEqual(sha(self.claim['top_approval']),self.claim['top_approval_sha256'])
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),self.claim['STOP_sha256'])
        canonical=json.loads((BASE.parent/'review-64/final-review-64.json').read_text())
        for row in canonical['records']:self.assertEqual(sha(row['model']),row['model_sha256'])
        for path,digest in canonical['protected_models'].items():self.assertEqual(sha(path),digest)


if __name__=='__main__':
    suite=unittest.TestSuite([Light83('test_strength_and_complete_remaining_json_bin_exact')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(Light83)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
