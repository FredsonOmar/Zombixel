"""Independent coverage/preservation checks; not a test of visual realism."""
from pathlib import Path
from collections import Counter
import hashlib,io,json,runpy,sys,unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-housing-video-exterior/review-65'
OUT=BASE/'roof-finish75'
RED='--baseline' in sys.argv
p=runpy.run_path(str(Path(__file__).with_name('test_fidelity65.py')),run_name='finish75_helpers')
h=p['h'];records=p['records']
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def image(obj,i):
    payload=bytes(obj.view(obj.doc['images'][i]['bufferView'])[0])
    with Image.open(io.BytesIO(payload)) as im:
        im.load();return np.asarray(im.convert('RGB'),dtype=np.int16)


class Finish75(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for c in ('conservado','envelhecido'):
            name='bloco_baixo_video_'+c+'.glb';before=BASE/'roof-finish74/candidate'/name
            a=h.Audit(before if RED else OUT/'candidate'/name);b=h.Audit(before)
            for obj in (a,b):
                report=obj.run()
                if report['errors']:raise AssertionError(report['errors'])
            cls.items.append((c,a,b))

    def test_bounded_reduction_of_dark_coverage(self):
        for c,a,b in self.items:
            new,old=image(a,33),image(b,33)
            self.assertEqual(new.shape,(512,1024,3))
            diff=new-old
            changed=np.any(diff!=0,axis=2)
            self.assertGreater(np.count_nonzero(changed),0)
            # Less tint must move toward the actual scan channel, including
            # rare existing grains darker than the olive tint itself.
            sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
            from materials import tinted_scan
            grain=np.asarray(tinted_scan('concrete_floor_worn_001',
                             (120,116,104) if c=='envelhecido' else (140,137,127),1.35),dtype=np.int32)
            yy,xx=np.mgrid[0:512,0:1024]
            world_x=5.30+(xx+.5)/1024*4.40
            world_z=4.05+(yy+.5)/512*2.01
            gx=np.floor(np.mod(world_x/3,1)*grain.shape[1]).astype(int)
            gy=np.floor(np.mod(world_z/3,1)*grain.shape[0]).astype(int)
            direction=grain[gy,gx]-np.array((59,64,43))
            self.assertTrue(np.all(diff.astype(np.int32)*direction>=0),
                            'Coverage change must move toward the original scan, never further into tint')
            self.assertLessEqual(int(diff.max()),40)
            # Core excludes all rear/front/side border bands. Changes here
            # establish that independent interior darkening was actually removed.
            yy,xx=np.mgrid[0:512,0:1024]
            x=5.30+(xx+.5)/1024*4.4;z=4.05+(yy+.5)/512*2.01
            core=(x>6.2)&(x<8.8)&(z>4.9)&(z<5.7)
            self.assertGreater(np.count_nonzero(changed&core),0)
            print('COVERAGE75',c,'changed_pixels',int(changed.sum()),'core_changed',int((changed&core).sum()),'max_rgb_delta',int(diff.max()),flush=True)

    def test_geometry_uvs_and_material_fields_preserved(self):
        def normalized(obj):
            result=Counter()
            for (role,corners),count in records(obj).items():
                if role in ('primary_canopy_top_finish74','primary_canopy_top_finish75'):role='roof_top_equivalent'
                result[role,corners]+=count
            return result
        for c,a,b in self.items:
            self.assertEqual(normalized(a),normalized(b))
            self.assertEqual(a.doc['nodes'][0]['extras'],b.doc['nodes'][0]['extras'])
            self.assertEqual(a.doc['materials'][:-1],b.doc['materials'][:-1])
            new=dict(a.doc['materials'][-1]);old=dict(b.doc['materials'][-1])
            for item in (new,old):item.pop('name');item.pop('extras')
            self.assertEqual(new,old)
            self.assertEqual(a.doc['textures'],b.doc['textures'])
            self.assertEqual(a.doc['samplers'],b.doc['samplers'])
            self.assertTrue(h.audit_tangent_basis(a)['passed'])
            self.assertEqual(a.stats['degenerate_triangles'],0)

    def test_other33images_and_prior_models_preserved(self):
        for c,a,b in self.items:
            self.assertEqual(len(a.doc['images']),34)
            for i in range(33):self.assertEqual(bytes(a.view(a.doc['images'][i]['bufferView'])[0]),bytes(b.view(b.doc['images'][i]['bufferView'])[0]))
        claim=json.loads((OUT/'claim.json').read_text())
        for row in claim['before74_models']:self.assertEqual(sha(row['path']),row['sha256'])
        prev=json.loads((BASE/'roof-finish74/delivery74.json').read_text())
        for rel,digest in prev['sources'].items():self.assertEqual(sha(ROOT/rel),digest)
        prev=json.loads((BASE.parent/'review-64/final-review-64.json').read_text())
        for row in prev['records']:self.assertEqual(sha(row['model']),row['model_sha256'])
        for path,digest in prev['protected_models'].items():self.assertEqual(sha(path),digest)
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),claim['STOP_sha256'])


if __name__=='__main__':
    suite=unittest.TestSuite([Finish75('test_bounded_reduction_of_dark_coverage')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(Finish75)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
