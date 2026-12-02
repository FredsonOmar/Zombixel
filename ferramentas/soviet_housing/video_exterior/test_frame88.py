"""Independent frame88 coverage, exact exported-corner and resource preservation."""
from pathlib import Path
from collections import Counter
import copy,hashlib,json,runpy,struct,sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-housing-video-exterior/review-65'
OUT=BASE/'door-frame88'
RED='--baseline' in sys.argv
prior=runpy.run_path(str(Path(__file__).with_name('test_fidelity65.py')),run_name='frame88_checks')
h=prior['h'];records=prior['records'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def selected(corners):
    tri=np.asarray([dict(c)['POSITION'] for c in corners])
    boxes=[((6.7449,.7299,4.1899),(6.8251,2.7901,4.2901)),((8.1749,.7299,4.1899),(8.2551,2.7901,4.2901)),((6.7249,2.7199,4.1899),(8.2751,2.8001,4.2901))]
    return any(((tri>=np.asarray(lo))&(tri<=np.asarray(hi))).all() for lo,hi in boxes)


def binary(path):
    data=Path(path).read_bytes();n=struct.unpack_from('<I',data,12)[0];return data[28+n:]


class Frame88(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.claim=json.loads((OUT/'claim.json').read_text());cls.items=[]
        for row in cls.claim['before87_models']:
            old=h.Audit(Path(row['path']));new=h.Audit(Path(row['path']) if RED else OUT/'candidate'/Path(row['path']).name)
            for obj in (old,new):
                result=obj.run()
                if result['errors']:raise AssertionError(result['errors'])
            cls.items.append((old,new))

    def test_frame_brown_and_no_grey_inside_selected_bars(self):
        for old,new in self.items:
            frame=Counter({key:n for key,n in records(new).items() if key[0]=='primary_entrance_brown_leaf' and selected(key[1])})
            existing=sum(n for (role,corners),n in records(old).items() if role=='primary_entrance_brown_leaf' and selected(corners))
            self.assertEqual(sum(frame.values())-existing,84)
            meshes=[m for m in new.doc['meshes'] if m['name']=='primary_door_frame88'];self.assertEqual(len(meshes),1)
            self.assertEqual(sum(new.doc['accessors'][p['indices']]['count']//3 for p in meshes[0]['primitives']),84)
            grey=Counter({key:n for key,n in records(new).items() if key[0]=='galvanized_steel' and selected(key[1])})
            self.assertFalse(grey)
            self.assertEqual(new.stats['degenerate_triangles'],0);self.assertTrue(h.audit_tangent_basis(new)['passed'])

    def test_exact87corner_attributes_except84material_assignments(self):
        for old,new in self.items:
            before,after=records(old),records(new)
            expected=Counter()
            for (role,corners),n in before.items():
                if role=='galvanized_steel' and selected(corners):role='primary_entrance_brown_leaf'
                expected[role,corners]+=n
            self.assertEqual(after,expected)
            removed,added=before-after,after-before;self.assertEqual(sum(removed.values()),84);self.assertEqual(sum(added.values()),84)
            self.assertEqual({r for r,c in removed},{'galvanized_steel'});self.assertEqual({r for r,c in added},{'primary_entrance_brown_leaf'})
            self.assertEqual(new.doc['materials'],old.doc['materials']);self.assertEqual(new.doc['images'],old.doc['images'])
            self.assertEqual(binary(new.path)[:len(binary(old.path))],binary(old.path))
            for image in old.doc['images']:self.assertEqual(bytes(new.view(image['bufferView'])[0]),bytes(old.view(image['bufferView'])[0]))
            normalized=copy.deepcopy(new.doc);normalized['nodes']=normalized['nodes'][:-1];normalized['nodes'][0]['children']=normalized['nodes'][0]['children'][:-1];normalized['nodes'][0]['extras'].pop('doorframe_assignment88')
            for key in ('meshes','bufferViews','accessors','buffers'):normalized[key]=copy.deepcopy(old.doc[key])
            self.assertEqual(normalized,old.doc)

    def test_source_choice_top79_STOP_canonical14_preserved(self):
        c=self.claim
        for row in c['before87_models']:self.assertEqual(sha(row['path']),row['sha256'])
        for key in ('reference','top_approval','previous_delivery'):self.assertEqual(sha(c[key]),c[key+'_sha256'])
        previous=json.loads(Path(c['previous_delivery']).read_text())
        for path,digest in previous['sources'].items():self.assertEqual(sha(path),digest)
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),c['STOP_sha256'])
        canonical=json.loads((BASE.parent/'review-64/final-review-64.json').read_text())
        for row in canonical['records']:self.assertEqual(sha(row['model']),row['model_sha256'])
        self.assertEqual(len(canonical['protected_models']),14)
        for path,digest in canonical['protected_models'].items():self.assertEqual(sha(path),digest)


if __name__=='__main__':
    suite=unittest.TestSuite([Frame88('test_frame_brown_and_no_grey_inside_selected_bars')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(Frame88)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
