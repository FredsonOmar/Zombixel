"""Exported albedo85 checks; cosmetic paint loss, no physical relief claims."""
from pathlib import Path
from collections import Counter
import copy,hashlib,io,json,runpy,struct,sys,unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-housing-video-exterior/review-65'
OUT=BASE/'entry-wear85'
RED='--baseline' in sys.argv
prior=runpy.run_path(str(Path(__file__).with_name('test_fidelity65.py')),run_name='wear85_checks')
h=prior['h'];records=prior['records'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
ROLE='primary_headwall_bluegreen61'


def blob(path):
    data=Path(path).read_bytes();n=struct.unpack_from('<I',data,12)[0];return data[28+n:]


def normalized_records(a):
    result=Counter()
    for (role,corners),count in records(a).items():
        if role==ROLE:corners=tuple(tuple((k,v) for k,v in corner if k!='TEXCOORD_1') for corner in corners)
        result[role,corners]+=count
    return result


class Wear85(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.claim=json.loads((OUT/'claim.json').read_text());cls.items=[]
        for row in cls.claim['before84_models']:
            old=h.Audit(Path(row['path']));new=h.Audit(Path(row['path']) if RED else OUT/'candidate'/Path(row['path']).name)
            for a in (old,new):
                result=a.run()
                if result['errors']:raise AssertionError(result['errors'])
            cls.items.append((old,new))

    def test_aged_raster_bounds_and_asymmetric_coverage(self):
        old,new=self.items[1];self.assertEqual(len(new.doc['images']),35)
        material=next(m for m in new.doc['materials'] if m['name']==ROLE);texture=material['pbrMetallicRoughness']['baseColorTexture'];self.assertEqual(texture['texCoord'],1)
        image=new.doc['textures'][texture['index']]['source'];self.assertEqual(image,34)
        with Image.open(io.BytesIO(bytes(new.view(new.doc['images'][image]['bufferView'])[0]))) as im:
            im.load();self.assertEqual(im.size,(1024,1024));self.assertEqual(im.mode,'RGB');pixels=np.array(im)
        changed=np.any(pixels!=np.array((59,103,103)),axis=2)
        yy,xx=np.mgrid[0:1024,0:1024];x=5.9+(xx+.5)/1024*3.2;y=3.3-(yy+.5)/1024*2.8
        allowed=(((x>6.44)&(x<6.72))|((x>8.28)&(x<8.55)))&(y>.72)&(y<2.73)
        self.assertFalse(np.any(changed&~allowed));self.assertGreater(int(changed.sum()),2000);self.assertLess(int(changed.sum()),100000)
        self.assertGreater(int((changed&(x>8)).sum()),int((changed&(x<7)).sum())*1.5)
        producer=runpy.run_path(str(Path(__file__).with_name('paint_loss85.py')),run_name='wear85_controlled_raster_oracle')
        self.assertTrue(np.array_equal(pixels,np.array(producer['artwork']())),'Source-derived oracle, not independent appearance check')

    def test_geometry_uvs_old_payloads_and_conserved_exact(self):
        old,new=self.items[0];self.assertEqual(sha(old.path),sha(new.path))
        old,new=self.items[1];self.assertEqual(normalized_records(old),normalized_records(new))
        self.assertEqual(blob(new.path)[:len(blob(old.path))],blob(old.path))
        self.assertEqual(new.doc['bufferViews'][:-5],old.doc['bufferViews']);self.assertEqual(new.doc['accessors'][:-4],old.doc['accessors'])
        for i in range(34):self.assertEqual(bytes(new.view(new.doc['images'][i]['bufferView'])[0]),bytes(old.view(old.doc['images'][i]['bufferView'])[0]))
        count=0;users=0
        for mesh in new.doc['meshes']:
            for primitive in mesh['primitives']:
                if new.doc['materials'][primitive['material']]['name']!=ROLE:continue
                positions=new.accessor(primitive['attributes']['POSITION'])[1];uvs=new.accessor(primitive['attributes']['TEXCOORD_1'])[1];ids=new.accessor(primitive['indices'])[1]
                for row in ids:
                    p=positions[row[0]];expected=(float(np.float32((p[0]-5.9)/3.2)),float(np.float32((3.3-p[1])/2.8)))
                    self.assertEqual(tuple(uvs[row[0]]),expected)
                users+=1;count+=len(ids)//3
        self.assertEqual((users,count),(4,126))
        material=next(m for m in new.doc['materials'] if m['name']==ROLE);before=next(m for m in old.doc['materials'] if m['name']==ROLE)
        pbr=copy.deepcopy(material['pbrMetallicRoughness']);self.assertEqual(pbr.pop('baseColorFactor'),[1,1,1,1]);pbr.pop('baseColorTexture');oldpbr=copy.deepcopy(before['pbrMetallicRoughness']);oldpbr.pop('baseColorFactor');self.assertEqual(pbr,oldpbr)
        self.assertEqual(material['extras']['previous_extras84'],before['extras'])
        normalized=copy.deepcopy(new.doc);normalized['nodes'][0]['extras'].pop('paint_assignment85')
        for key in ('materials','images','textures','samplers','bufferViews','accessors','buffers'):normalized[key]=copy.deepcopy(old.doc[key])
        for a,b in zip(old.doc['meshes'],normalized['meshes']):
            for p,q in zip(a['primitives'],b['primitives']):
                if old.doc['materials'][p['material']]['name']==ROLE:
                    if 'TEXCOORD_1' in p['attributes']:q['attributes']['TEXCOORD_1']=p['attributes']['TEXCOORD_1']
                    else:q['attributes'].pop('TEXCOORD_1')
        self.assertEqual(normalized,old.doc)
        self.assertTrue(h.audit_tangent_basis(new)['passed'])

    def test_previous_sources_models_acceptance_and_stop(self):
        for row in self.claim['before84_models']:self.assertEqual(sha(row['path']),row['sha256'])
        self.assertEqual(sha(self.claim['previous_delivery']),self.claim['previous_delivery_sha256'])
        previous=json.loads(Path(self.claim['previous_delivery']).read_text())
        for p,digest in previous['sources'].items():self.assertEqual(sha(p),digest)
        self.assertEqual(sha(self.claim['top_approval']),self.claim['top_approval_sha256']);self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),self.claim['STOP_sha256'])
        canonical=json.loads((BASE.parent/'review-64/final-review-64.json').read_text())
        for row in canonical['records']:self.assertEqual(sha(row['model']),row['model_sha256'])
        for p,digest in canonical['protected_models'].items():self.assertEqual(sha(p),digest)


if __name__=='__main__':
    suite=unittest.TestSuite([Wear85('test_aged_raster_bounds_and_asymmetric_coverage')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(Wear85)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
