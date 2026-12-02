"""Independent colour-only preservation observer; no producer imports."""
from pathlib import Path
import copy,hashlib,io,json,struct,sys,unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/commercial-office-tower/revision-05'
BASE=ROOT/'assets/environment_3d/commercial_office_tower/edificio_comercial_10_acabamento04.glb'
MODEL=OUT/'candidate-b/edificio_comercial_contatos05.glb'
if '--model' in sys.argv:
    i=sys.argv.index('--model');MODEL=Path(sys.argv[i+1]);del sys.argv[i:i+2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
    raw=p.read_bytes();assert struct.unpack_from('<4sII',raw)==(b'glTF',2,len(raw));n,k=struct.unpack_from('<I4s',raw,12);assert k==b'JSON';s,k=struct.unpack_from('<I4s',raw,20+n);assert k==b'BIN\0';return json.loads(raw[20:20+n]),raw[28+n:28+n+s]
def image(doc,b,index):
    v=doc['bufferViews'][doc['images'][index]['bufferView']];o=v.get('byteOffset',0);raw=b[o:o+v['byteLength']];im=Image.open(io.BytesIO(raw));im.load();return np.array(im),raw
class ContactsChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.old,cls.ob=read(BASE);cls.doc,cls.bin=read(MODEL)
    def test_changed_scope_is_exactly_two_existing_colour_images(self):
        changes=[i for i in range(len(self.old['images'])) if image(self.old,self.ob,i)[1]!=image(self.doc,self.bin,i)[1]]
        self.assertEqual(changes,[7,10]);self.assertEqual(len(self.doc['images']),len(self.old['images']))
    def test_entire_old_binary_exact(self):self.assertEqual(self.bin[:len(self.ob)],self.ob)
    def test_json_unchanged_except_two_image_views_and_appended_storage(self):
        d=copy.deepcopy(self.doc)
        self.assertEqual(len(d['bufferViews']),len(self.old['bufferViews'])+2)
        for i in [7,10]:
            self.assertEqual(set(d['images'][i]),set(self.old['images'][i]));d['images'][i]['bufferView']=self.old['images'][i]['bufferView']
        d['bufferViews']=d['bufferViews'][:-2];d['buffers'][0]['byteLength']=self.old['buffers'][0]['byteLength']
        self.assertEqual(d,self.old)
    def test_pixels_outside_contact_bands_exact_and_bounded_inside(self):
        for index,lo,hi,bands in [(7,5.715000152587891,5.965000152587891,[(5.715000152587891,5.965000152587891)]),(10,.05999999865889549,3.565000057220459,[(.05999999865889549,.4399999976158142),(3.315000057220459,3.565000057220459)])]:
            a,_=image(self.old,self.ob,index);b,_=image(self.doc,self.bin,index);self.assertEqual(a.shape,(1024,2048,3));self.assertEqual(b.shape,a.shape)
            y=np.linspace(hi,lo,1024);allowed=np.zeros(1024,bool)
            for bottom,top in bands:allowed|=(y>=bottom)&(y<=top)&(((top-y)<=.115)|((y-bottom)<=.024))
            self.assertTrue(np.array_equal(a[~allowed],b[~allowed]));self.assertGreater(int(np.count_nonzero(np.any(a!=b,axis=2))),1000)
            self.assertTrue(np.all(b<=a));self.assertLessEqual(int((a.astype(int)-b.astype(int)).max()),30)
    def test_base_and_dependencies_frozen(self):
        self.assertEqual(sha(BASE),'9bedbb5efc380fb67a1aa74ae611f4b4dc693136cdea5ee629e4e06e4b5cd2fa')
        c=json.loads((OUT/'contract.json').read_text(encoding='utf8'))
        for p,h in c['snapshot'].items():self.assertEqual(sha(Path(p)),h,p)
if __name__=='__main__':unittest.main(verbosity=2)
