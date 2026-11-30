"""Fixture81 exported resource/scope/contact checks, not approval of appearance."""
from pathlib import Path
from collections import Counter
import copy,hashlib,json,runpy,struct,sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-housing-video-exterior/review-65'
OUT=BASE/'entrance-bulb81'
RED='--baseline' in sys.argv
helpers=runpy.run_path(str(Path(__file__).with_name('test_fidelity65.py')),run_name='bulb81_checks')
h=helpers['h'];records=helpers['records'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
ROLES={'primary_lamp81_mount','primary_lamp81_socket','primary_lamp81_bulb'}


def binary(path):
    data=Path(path).read_bytes();n=struct.unpack_from('<I',data,12)[0];return data[28+n:]


class Bulb81(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.claim=json.loads((OUT/'claim.json').read_text());cls.items=[]
        for row in cls.claim['before79_models']:
            before=h.Audit(Path(row['path']));after=h.Audit(Path(row['path']) if RED else OUT/'candidate-fixed'/Path(row['path']).name)
            for a in (before,after):
                result=a.run()
                if result['errors']:raise AssertionError(result['errors'])
            cls.items.append((before,after))

    def test_bulb_inventory_shape_contact_and_clearance(self):
        for old,new in self.items:
            roles=Counter()
            for mesh in new.doc['meshes']:
                for primitive in mesh['primitives']:
                    name=new.doc['materials'][primitive['material']]['name']
                    if name in ROLES:roles[name]+=new.doc['accessors'][primitive['indices']]['count']//3
            self.assertEqual(roles,{'primary_lamp81_mount':192,'primary_lamp81_socket':192,'primary_lamp81_bulb':448})
            roof=h.geometry(new,{'exposed_concrete'})
            mount=h.geometry(new,{'primary_lamp81_mount'})
            socket=h.geometry(new,{'primary_lamp81_socket'})
            bulb=h.geometry(new,{'primary_lamp81_bulb'})
            m=3.02+.27*(4.84-4.05)/2.01-.0005
            for x,z in ((7.5,4.84),(7.54,4.84),(7.5,4.88),(7.46,4.82)):
                roofhit=h.ray((x,3.5,z),(0,-1,0),roof)[0]
                mounthit=h.ray((x,3.5,z),(0,-1,0),mount)[0]
                self.assertAlmostEqual(mounthit-roofhit,.0005,places=5)
            for surface,radius,depth in ((socket,.02,.024),(bulb,.015,.068)):
                hit=h.ray((7.5+radius,m+.1,4.84),(0,-1,0),surface)[0]
                self.assertAlmostEqual(m+.1-hit,m-depth,places=5)
            points=np.asarray(bulb).reshape(-1,3)
            self.assertAlmostEqual(float(points[:,1].min()),m-.218,places=5)
            self.assertAlmostEqual(float(points[:,0].max()-points[:,0].min()),.112,places=5)
            self.assertGreater(float(points[:,1].min()),2.79+.10)
            self.assertTrue(h.audit_tangent_basis(new)['passed'])
            self.assertEqual(new.stats['degenerate_triangles'],0)

    def test_only_two_old_fixture_parts_removed_all_roof_exact(self):
        for old,new in self.items:
            before,after=records(old),records(new);removed=before-after;added=after-before
            self.assertEqual(sum(removed.values()),56);self.assertEqual(sum(added.values()),832)
            self.assertEqual({role for role,c in removed},{'galvanized_steel','primary_fixture_muted_unlit51'})
            self.assertEqual({role for role,c in added},ROLES)
            for role,corners in removed:
                for corner in corners:
                    x,y,z=dict(corner)['POSITION'];self.assertTrue(7.13<x<7.87 and 3.05<y<3.15 and 4.75<z<4.93)
            for role,corners in added:
                for corner in corners:
                    x,y,z=dict(corner)['POSITION'];self.assertTrue(7.40<x<7.60 and 2.89<y<3.15 and 4.74<z<4.94)
            for role in ('primary_canopy_top_finish75','weathered_roof_metal'):
                self.assertEqual(Counter({k:v for k,v in before.items() if k[0]==role}),Counter({k:v for k,v in after.items() if k[0]==role}))
            self.assertEqual(binary(new.path)[:len(binary(old.path))],binary(old.path))
            self.assertEqual(new.doc['materials'][:-3],old.doc['materials']);self.assertEqual(new.doc['images'],old.doc['images']);self.assertEqual(len(new.doc['images']),34)
            for i in range(34):self.assertEqual(bytes(new.view(new.doc['images'][i]['bufferView'])[0]),bytes(old.view(old.doc['images'][i]['bufferView'])[0]))
            self.assertEqual(new.doc['bufferViews'][:len(old.doc['bufferViews'])],old.doc['bufferViews']);self.assertEqual(new.doc['accessors'][:len(old.doc['accessors'])],old.doc['accessors'])
            self.assertEqual(new.doc['nodes'][0]['extras']['components'],old.doc['nodes'][0]['extras']['components'])
            self.assertEqual(len(new.doc['nodes']),len(old.doc['nodes'])+2)
            for a,b in zip(old.doc['meshes'],new.doc['meshes']):
                if old.doc['materials'][a['primitives'][0]['material']]['name']=='primary_fixture_muted_unlit51':
                    self.assertEqual(new.doc['materials'][b['primitives'][0]['material']]['name'],'primary_lamp81_bulb')
                    continue
                a=copy.deepcopy(a);b=copy.deepcopy(b)
                for p,q in zip(a['primitives'],b['primitives']):q['indices']=p['indices']
                self.assertEqual(a,b)
            material=new.doc['materials'][-1];self.assertEqual(material['emissiveFactor'],[1,.72,.38]);self.assertEqual(material['extensions']['KHR_materials_emissive_strength']['emissiveStrength'],30)

    def test_preserved_acceptance_sources_and_canonical(self):
        for row in self.claim['before79_models']:self.assertEqual(sha(row['path']),row['sha256'])
        self.assertEqual(sha(self.claim['top_approval']),self.claim['top_approval_sha256'])
        self.assertEqual(sha(self.claim['reference']),self.claim['reference_sha256'])
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),self.claim['STOP_sha256'])
        canonical=json.loads((BASE.parent/'review-64/final-review-64.json').read_text())
        for row in canonical['records']:self.assertEqual(sha(row['model']),row['model_sha256'])
        for path,digest in canonical['protected_models'].items():self.assertEqual(sha(path),digest)


if __name__=='__main__':
    suite=unittest.TestSuite([Bulb81('test_bulb_inventory_shape_contact_and_clearance')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(Bulb81)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
