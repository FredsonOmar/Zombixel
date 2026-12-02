"""Edge80 exact material/geometry scope checks, not appearance approval."""
from pathlib import Path
import copy,hashlib,json,runpy,struct,sys,unittest
from collections import Counter
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-housing-video-exterior/review-65'
OUT=BASE/'edge-tone80'
RED='--baseline' in sys.argv
helpers=runpy.run_path(str(Path(__file__).with_name('test_fidelity65.py')),run_name='edge80_helpers')
h=helpers['h'];records=helpers['records']
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def binary(path):
    data=Path(path).read_bytes();n=struct.unpack_from('<I',data,12)[0];return data[28+n:]


class Edge80(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.claim=json.loads((OUT/'claim.json').read_text());cls.items=[]
        for row in cls.claim['before79_models']:
            old=h.Audit(Path(row['path']));new=h.Audit(Path(row['path']) if RED else OUT/'candidate-refined'/Path(row['path']).name)
            for a in (old,new):
                result=a.run()
                if result['errors']:raise AssertionError(result['errors'])
            cls.items.append((old,new))

    def test_exact_role_split112_and_bounds(self):
        for old,new in self.items:
            before,after=records(old),records(new)
            removed,added=before-after,after-before
            self.assertEqual(sum(removed.values()),112)
            self.assertEqual(sum(added.values()),112)
            self.assertEqual(Counter({corners:count for (role,corners),count in removed.items()}),Counter({corners:count for (role,corners),count in added.items()}))
            self.assertEqual({role for role,corners in removed},{'weathered_roof_metal'})
            self.assertEqual({role for role,corners in added},{'primary_canopy_edge_tone80'})
            for role,corners in added:
                for corner in corners:
                    x,y,z=dict(corner)['POSITION']
                    self.assertTrue(5.25<x<9.75 and 2.95<y<3.70 and 4<z<6.15)

    def test_complete_resource_preservation_and_only_new_material(self):
        for old,new in self.items:
            before,doc=old.doc,new.doc
            self.assertEqual(doc['materials'][:-1],before['materials'])
            self.assertEqual(len(doc['materials']),len(before['materials'])+1)
            mat=copy.deepcopy(doc['materials'][-1]);self.assertEqual(mat.pop('name'),'primary_canopy_edge_tone80');mat.pop('extras')
            rgb=[]
            for v in (120,126,129):
                s=v/255;rgb.append(((s+.055)/1.055)**2.4)
            self.assertEqual(mat['pbrMetallicRoughness'].pop('baseColorFactor'),rgb+[1])
            source=copy.deepcopy(next(m for m in before['materials'] if m['name']=='weathered_roof_metal'))
            source.pop('name');source['pbrMetallicRoughness'].pop('baseColorFactor');self.assertEqual(mat,source)
            bb=binary(old.path);nb=binary(new.path);self.assertEqual(nb[:len(bb)],bb)
            self.assertEqual(doc['bufferViews'][:len(before['bufferViews'])],before['bufferViews'])
            self.assertEqual(doc['accessors'][:len(before['accessors'])],before['accessors'])
            self.assertEqual(len(doc['bufferViews']),len(before['bufferViews'])+2)
            self.assertEqual(len(doc['accessors']),len(before['accessors'])+2)
            self.assertEqual(len(doc['images']),34);self.assertEqual(doc['images'],before['images'])
            for i in range(34):self.assertEqual(bytes(new.view(doc['images'][i]['bufferView'])[0]),bytes(old.view(before['images'][i]['bufferView'])[0]))
            normalized=copy.deepcopy(doc)
            for key in ('meshes','materials','accessors','bufferViews','buffers'):normalized[key]=copy.deepcopy(before[key])
            self.assertEqual(normalized,before)
            for index,(m,prior) in enumerate(zip(doc['meshes'],before['meshes'])):
                priorroles=[before['materials'][p['material']]['name'] for p in prior['primitives']]
                if 'weathered_roof_metal' not in priorroles:self.assertEqual(m,prior)
                else:
                    self.assertEqual(len(prior['primitives']),1);self.assertEqual(len(m['primitives']),2)
                    for p in m['primitives']:
                        normalized=copy.deepcopy(p);normalized['indices']=prior['primitives'][0]['indices'];normalized['material']=prior['primitives'][0]['material'];self.assertEqual(normalized,prior['primitives'][0])
            self.assertTrue(h.audit_tangent_basis(new)['passed'])

    def test_previous_and_canonical_protected(self):
        for row in self.claim['before79_models']:self.assertEqual(sha(row['path']),row['sha256'])
        previous=json.loads(Path(self.claim['previous_delivery']).read_text())
        self.assertEqual(sha(self.claim['previous_delivery']),self.claim['previous_delivery_sha256'])
        for path,digest in previous['sources'].items():self.assertEqual(sha(path),digest)
        canonical=json.loads((BASE.parent/'review-64/final-review-64.json').read_text())
        for row in canonical['records']:self.assertEqual(sha(row['model']),row['model_sha256'])
        for path,digest in canonical['protected_models'].items():self.assertEqual(sha(path),digest)
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),self.claim['STOP_sha256'])


if __name__=='__main__':
    suite=unittest.TestSuite([Edge80('test_exact_role_split112_and_bounds')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(Edge80)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
