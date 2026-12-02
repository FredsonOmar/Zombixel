"""Actual left-pier84 material assignment and exact83 preservation checks."""
from pathlib import Path
from collections import Counter
import copy,hashlib,json,runpy,struct,sys,unittest
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-housing-video-exterior/review-65'
OUT=BASE/'left-pier84'
RED='--baseline' in sys.argv
prior=runpy.run_path(str(Path(__file__).with_name('test_fidelity65.py')),run_name='pier84_checks')
h=prior['h'];records=prior['records'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def blob(path):
    data=Path(path).read_bytes();n=struct.unpack_from('<I',data,12)[0];return data[28+n:]


class Pier84(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.claim=json.loads((OUT/'claim-refined84.json').read_text());cls.items=[]
        for row in cls.claim['before83_models']:
            old=h.Audit(Path(row['path']));new=h.Audit(Path(row['path']) if RED else OUT/'candidate-complete'/Path(row['path']).name)
            for a in (old,new):
                result=a.run()
                if result['errors']:raise AssertionError(result['errors'])
            cls.items.append((old,new))

    def test_only_left_wall_and_entry_overlays_change_role(self):
        for old,new in self.items:
            before,after=records(old),records(new);removed=before-after;added=after-before
            self.assertEqual(sum(removed.values()),122);self.assertEqual(sum(added.values()),122)
            self.assertEqual({role for role,c in removed},{'exposed_aggregate_facade','primary_front_faded_rose_plinth','primary_horizontal_panel_sealant'})
            self.assertEqual({role for role,c in added},{'primary_headwall_bluegreen61'})
            priorcorners=Counter();newcorners=Counter();roles=Counter()
            for (role,corners),count in removed.items():priorcorners[corners]+=count;roles[role]+=count
            for (role,corners),count in added.items():newcorners[corners]+=count
            self.assertEqual(priorcorners,newcorners)
            self.assertEqual(roles,{'exposed_aggregate_facade':2,'primary_front_faded_rose_plinth':60,'primary_horizontal_panel_sealant':60})
            for role,corners in removed:
                for corner in corners:
                    x,y,z=dict(corner)['POSITION']
                    if role=='exposed_aggregate_facade':self.assertTrue(6<=x<=6.725 and .55<=y<=3.25 and abs(z-4.5)<1e-7)
                    else:self.assertTrue((6<=x<=6.7101 or 8.2899<=x<=9) and .5499<=y<=1.8701 and 4.505<=z<=4.5501)
            self.assertEqual(sum(n for (role,c),n in before.items() if role=='primary_headwall_bluegreen61'),4)
            self.assertEqual(sum(n for (role,c),n in after.items() if role=='primary_headwall_bluegreen61'),126)

    def test_all_other_json_buffers_materials_maps_and_tangents(self):
        for old,new in self.items:
            self.assertEqual(blob(new.path)[:len(blob(old.path))],blob(old.path))
            self.assertEqual(new.doc['materials'],old.doc['materials']);self.assertEqual(new.doc['images'],old.doc['images']);self.assertEqual(len(new.doc['images']),34)
            for i in range(34):self.assertEqual(bytes(new.view(new.doc['images'][i]['bufferView'])[0]),bytes(old.view(old.doc['images'][i]['bufferView'])[0]))
            self.assertEqual(new.doc['bufferViews'][:-6],old.doc['bufferViews']);self.assertEqual(new.doc['accessors'][:-6],old.doc['accessors'])
            normalized=copy.deepcopy(new.doc);normalized['nodes'][0]['extras'].pop('paint_assignment84')
            for key in ('meshes','buffers','accessors','bufferViews'):normalized[key]=copy.deepcopy(old.doc[key])
            self.assertEqual(normalized,old.doc)
            source=None
            for a,b in zip(old.doc['meshes'],new.doc['meshes']):
                roles={old.doc['materials'][p['material']]['name'] for p in a['primitives']}
                if roles in ({'exposed_aggregate_facade'},{'primary_front_faded_rose_plinth'},{'primary_horizontal_panel_sealant'}):
                    source=a['primitives'][0];adjusted=copy.deepcopy(b);adjusted['primitives'][0]['indices']=source['indices'];self.assertEqual(adjusted,a)
                elif roles=={'primary_headwall_bluegreen61'}:
                    self.assertEqual(b['primitives'][:-3],a['primitives'])
                    sourceattrs=[m['primitives'][0]['attributes'] for m in old.doc['meshes'] if old.doc['materials'][m['primitives'][0]['material']]['name'] in ('exposed_aggregate_facade','primary_front_faded_rose_plinth','primary_horizontal_panel_sealant')]
                    for extra in b['primitives'][-3:]:self.assertIn(extra['attributes'],sourceattrs)
                else:self.assertEqual(a,b)
            self.assertTrue(h.audit_tangent_basis(new)['passed'])

    def test_previous_models_sources_approval_and_stop(self):
        for row in self.claim['before83_models']:self.assertEqual(sha(row['path']),row['sha256'])
        self.assertEqual(sha(self.claim['previous_delivery']),self.claim['previous_delivery_sha256'])
        previous=json.loads(Path(self.claim['previous_delivery']).read_text())
        for path,digest in previous['sources'].items():self.assertEqual(sha(path),digest)
        self.assertEqual(sha(self.claim['top_approval']),self.claim['top_approval_sha256'])
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),self.claim['STOP_sha256'])
        canonical=json.loads((BASE.parent/'review-64/final-review-64.json').read_text())
        for row in canonical['records']:self.assertEqual(sha(row['model']),row['model_sha256'])
        for path,digest in canonical['protected_models'].items():self.assertEqual(sha(path),digest)


if __name__=='__main__':
    suite=unittest.TestSuite([Pier84('test_only_left_wall_and_entry_overlays_change_role')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(Pier84)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
