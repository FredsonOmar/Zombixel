"""Atlas79 checks: independent resource preservation and bounded raster changes.
Full expected artwork uses source-derived oracle, not independent visual truth.
"""
from pathlib import Path
import copy,hashlib,io,json,runpy,struct,sys,unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-housing-video-exterior/review-65'
OUT=BASE/'roof-patina79'
RED='--baseline' in sys.argv
prior=runpy.run_path(str(Path(__file__).with_name('test_fidelity65.py')),run_name='patina79_helpers')
h=prior['h']
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def read(path):
    data=Path(path).read_bytes();assert struct.unpack_from('<III',data)==(0x46546c67,2,len(data))
    length,kind=struct.unpack_from('<II',data,12);assert kind==0x4e4f534a
    size,kind=struct.unpack_from('<II',data,20+length);assert kind==0x004e4942 and 28+length+size==len(data)
    return json.loads(data[20:20+length]),data[28+length:]


def view(doc,blob,index):
    v=doc['bufferViews'][index];return blob[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]


def raster(doc,blob,index):
    with Image.open(io.BytesIO(view(doc,blob,doc['images'][index]['bufferView']))) as im:
        im.load();assert im.mode=='RGB' and im.size==(1024,512);return np.array(im)


class Patina79(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.claim=json.loads((OUT/'claim.json').read_text());cls.items=[]
        for row in cls.claim['before78_models']:
            old=Path(row['path']);path=old if RED else OUT/'candidate-soft'/old.name
            doc,blob=read(path);before,binbefore=read(old)
            cls.items.append((path,doc,blob,before,binbefore,old))

    def test_bounded_pixels_and_unchanged_centre(self):
        path,doc,blob,old,oldblob,_=self.items[1]
        slot=next(m for m in old['materials'] if m['name']=='primary_canopy_top_finish75')['pbrMetallicRoughness']['baseColorTexture']
        index=old['textures'][slot['index']]['source'];self.assertEqual(index,33)
        a=raster(doc,blob,index);b=raster(old,oldblob,index);changed=np.any(a!=b,axis=2)
        count=int(changed.sum());self.assertGreater(count,5000);self.assertLess(count,180000)
        yy,xx=np.mgrid[0:512,0:1024];x=5.30+(xx+.5)/1024*4.40;z=4.05+(yy+.5)/512*2.01
        allowed=(x>5.94)&(x<9.05)&(z>4.60)&(z<5.99)
        self.assertTrue(np.array_equal(a[~allowed],b[~allowed]))
        self.assertTrue(np.all(a<=b));self.assertLessEqual(int((b.astype(int)-a.astype(int)).max()),64)
        centre=(x>7.05)&(x<7.65)&(z>5.02)&(z<5.25)
        self.assertTrue(np.array_equal(a[centre],b[centre]),'Clear middle must remain exact78')
        producer=runpy.run_path(str(Path(__file__).with_name('build_patina79.py')),run_name='patina79_controlled_oracle')
        expected=np.array(producer['artwork'](Image.fromarray(b,'RGB'),json.loads((OUT/'guide79.json').read_text())))
        self.assertTrue(np.array_equal(a,expected),'Controlled source-derived artwork differs')

    def test_all_other_resource_bytes_and_json_exact(self):
        for path,doc,blob,before,binbefore,oldpath in self.items:
            if path.stem.endswith('_conservado'):
                self.assertEqual(sha(path),sha(oldpath));continue
            normalized=copy.deepcopy(doc)
            for i,(v,oldv) in enumerate(zip(doc['bufferViews'],before['bufferViews'])):
                if i!=before['images'][33]['bufferView']:
                    self.assertEqual(view(doc,blob,i),view(before,binbefore,i))
                normalized['bufferViews'][i]=copy.deepcopy(oldv)
            normalized['buffers']=copy.deepcopy(before['buffers'])
            self.assertEqual(normalized,before)
            self.assertEqual(len(doc['images']),34)
            for i in range(33):self.assertEqual(view(doc,blob,doc['images'][i]['bufferView']),view(before,binbefore,before['images'][i]['bufferView']))

    def test_parsers_tangents_and_preservation(self):
        for path,doc,blob,before,binbefore,oldpath in self.items:
            audit=h.Audit(path);report=audit.run();self.assertFalse(report['errors']);self.assertTrue(h.audit_tangent_basis(audit)['passed'])
            self.assertEqual(audit.stats['degenerate_triangles'],0)
        for row in self.claim['before78_models']:self.assertEqual(sha(row['path']),row['sha256'])
        previous=json.loads(Path(self.claim['previous_delivery']).read_text())
        self.assertEqual(sha(self.claim['previous_delivery']),self.claim['previous_delivery_sha256'])
        for rel,digest in previous['sources'].items():self.assertEqual(sha(ROOT/rel),digest)
        for row in previous['protected_before']['canonical64']:self.assertEqual(sha(row['model']),row['model_sha256'])
        for path,digest in previous['protected_before']['other_models'].items():self.assertEqual(sha(path),digest)
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),self.claim['STOP_sha256'])
        self.assertEqual(sha(OUT/'guide79.json'),self.claim['guide_sha256'])


if __name__=='__main__':
    suite=unittest.TestSuite([Patina79('test_bounded_pixels_and_unchanged_centre')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(Patina79)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
