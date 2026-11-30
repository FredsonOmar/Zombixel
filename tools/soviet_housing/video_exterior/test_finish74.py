"""Preservation and exact face-scope checks for local roof finish74."""
from pathlib import Path
from collections import Counter
import hashlib,io,json,runpy,sys,unittest
from PIL import Image
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-housing-video-exterior/review-65'
OUT=BASE/'roof-finish74'
RED='--baseline' in sys.argv
prior=runpy.run_path(str(Path(__file__).with_name('test_fidelity65.py')),run_name='finish74_helpers')
h=prior['h'];records=prior['records']
NAME='primary_canopy_top_finish74'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


class Finish74(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for c in ('conservado','envelhecido'):
            name='bloco_baixo_video_'+c+'.glb';before=BASE/'narrow-wings71/candidate'/name
            a=h.Audit(before if RED else OUT/'candidate'/name);b=h.Audit(before)
            for obj in (a,b):
                report=obj.run()
                if report['errors']:raise AssertionError(report['errors'])
            cls.items.append((c,a,b))

    def test_only_four_existing_top_triangles_remapped(self):
        for c,a,b in self.items:
            faces=h.geometry(a,{NAME});self.assertEqual(len(faces),4)
            for face in faces:
                for x,y,z in face:
                    expected=3.13+.25*(z-4.05)/2.01-.12/.69*max(0,5.89-x,x-9.11)
                    self.assertAlmostEqual(y,expected,places=5)
                    self.assertTrue(5.339<=x<=9.661 and 4.049<=z<=6.061)
            new=Counter()
            for (role,corners),count in records(a).items():
                if role==NAME:
                    trimmed=[]
                    for corner in corners:
                        attrs=dict(corner);x,y,z=attrs['POSITION']
                        self.assertIn('TEXCOORD_1',attrs)
                        u,v=attrs['TEXCOORD_1']
                        self.assertAlmostEqual(u,(x-5.30)/4.40,places=5)
                        self.assertAlmostEqual(v,(z-4.05)/2.01,places=5)
                        trimmed.append(tuple((key,value) for key,value in corner if key!='TEXCOORD_1'))
                    new['exposed_concrete',tuple(trimmed)]+=count
                else:new[role,corners]+=count
            self.assertEqual(new,records(b))
            self.assertEqual(a.doc['nodes'][0]['extras'],b.doc['nodes'][0]['extras'])
            self.assertEqual(a.stats['triangles'],b.stats['triangles'])

    def test_old_resources_exact_and_added_albedo_consumed(self):
        for c,a,b in self.items:
            self.assertEqual(a.doc['materials'][:-1],b.doc['materials'])
            self.assertEqual(a.doc['textures'][:-1],b.doc['textures'])
            self.assertEqual(a.doc['samplers'],b.doc['samplers'])
            self.assertEqual(len(a.doc['images']),34)
            for i in range(33):self.assertEqual(bytes(a.view(a.doc['images'][i]['bufferView'])[0]),bytes(b.view(b.doc['images'][i]['bufferView'])[0]))
            material=a.doc['materials'][-1];self.assertEqual(material['name'],NAME)
            texture=material['pbrMetallicRoughness']['baseColorTexture']['index']
            image=a.doc['textures'][texture]['source'];self.assertEqual(image,33)
            payload=bytes(a.view(a.doc['images'][image]['bufferView'])[0])
            with Image.open(io.BytesIO(payload)) as im:
                im.load();self.assertEqual(im.size,(1024,512));self.assertEqual(im.mode,'RGB')
                self.assertGreater(max(im.getextrema()[0])-min(im.getextrema()[0]),15)
            source=next(m for m in b.doc['materials'] if m['name']=='exposed_concrete')
            self.assertEqual(material['normalTexture'],source['normalTexture'])
            self.assertEqual(material['pbrMetallicRoughness']['baseColorTexture']['texCoord'],1)
            expected=dict(source['pbrMetallicRoughness']);actual=dict(material['pbrMetallicRoughness'])
            for key in ('baseColorTexture','baseColorFactor'):expected.pop(key,None);actual.pop(key,None)
            self.assertEqual(actual,expected)
            self.assertEqual(a.stats['degenerate_triangles'],0)
            self.assertTrue(h.audit_tangent_basis(a)['passed'])

    def test_preservation(self):
        c=json.loads((OUT/'claim.json').read_text())
        for row in c['before71_models']:self.assertEqual(sha(row['path']),row['sha256'])
        prev=json.loads((BASE/'narrow-wings71/delivery71.json').read_text())
        for rel,digest in prev['sources'].items():self.assertEqual(sha(ROOT/rel),digest)
        prev=json.loads((BASE.parent/'review-64/final-review-64.json').read_text())
        for row in prev['records']:self.assertEqual(sha(row['model']),row['model_sha256'])
        for path,digest in prev['protected_models'].items():self.assertEqual(sha(path),digest)
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),c['STOP_sha256'])


if __name__=='__main__':
    suite=unittest.TestSuite([Finish74('test_only_four_existing_top_triangles_remapped')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(Finish74)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
