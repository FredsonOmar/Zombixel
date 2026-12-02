"""107 independent footprint/preservation plus labelled shared-recipe raster oracle."""
from pathlib import Path
import copy,hashlib,io,json,runpy,sys,unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment107';RED='--baseline' in sys.argv
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:g=runpy.run_path(str(Path(__file__).with_name('test_panel96.py')))
finally:sys.argv=saved
h=g['h'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def raster(a):
    im=Image.open(io.BytesIO(bytes(a.view(a.doc['images'][40]['bufferView'])[0])));im.load();assert im.mode=='RGB' and im.size==(1024,1024);return im


def binary(p):
    b=p.read_bytes();n=int.from_bytes(b[12:16],'little');return b[28+n:]


class BelowSill107(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=json.loads((OUT/'claim.json').read_text());cls.items=[]
        for row in cls.c['source_models']:
            old=h.Audit(Path(row['path']));new=h.Audit(Path(row['path']) if RED else OUT/'candidate'/row['case']/Path(row['path']).name)
            for a in (old,new):assert not a.run()['errors']
            cls.items.append((old,new))

    def test_bounded_below_sill_dark_value_without_changing_exterior_above(self):
        x=6+3*(np.arange(1024)[None,:]+.5)/1024;y=5.95-2.7*(np.arange(1024)[:,None]+.5)/1024
        allowed=(x>6.73)&(x<8.27)&(y>3.43)&(y<4.015);core=(x>7.0)&(x<8.0)&(y>3.70)&(y<3.98)
        for old,new in self.items:
            a=np.asarray(raster(old));b=np.asarray(raster(new));diff=np.any(a!=b,axis=2)
            self.assertGreater(int(diff.sum()),50000);self.assertLess(int(diff.sum()),int(.112*1024**2));self.assertFalse(diff[~allowed].any());self.assertTrue((b<=a).all());ratio=b[core].astype(float)/a[core];self.assertLess(float(np.mean(ratio)),.75);self.assertGreater(float(ratio.min()),.535)
            self.assertTrue(np.array_equal(a[y.repeat(1024,axis=1)>4.015],b[y.repeat(1024,axis=1)>4.015]));self.assertEqual(new.doc['materials'][74]['pbrMetallicRoughness']['baseColorTexture'],{'index':40,'texCoord':2});self.assertEqual([(i,j) for i,m in enumerate(new.doc['meshes']) for j,p in enumerate(m['primitives']) if p['material']==74],[(1,1)])

    def test_shared_source_recipe_oracle_disclosed_separately_from_independent_bounds(self):
        layers=runpy.run_path(str(Path(__file__).with_name('surface_environment107.py')))['layers']
        for old,new in self.items:
            expected,alpha,allowed=layers(raster(old));self.assertTrue(np.array_equal(np.asarray(expected),np.asarray(raster(new))));self.assertEqual(float(alpha[~allowed].max()),0);self.assertGreater(float(alpha.max()),.35);self.assertLessEqual(float(alpha.max()),.46)

    def test_full_geometry_every_material_normal_roughness_otherimages_and_binalignment_exact(self):
        for old,new in self.items:
            self.assertEqual(new.doc['meshes'],old.doc['meshes']);self.assertEqual(new.doc['accessors'],old.doc['accessors']);self.assertEqual(new.doc['materials'],old.doc['materials']);self.assertEqual(new.doc['images'],old.doc['images']);self.assertEqual(new.doc['textures'],old.doc['textures']);self.assertEqual(new.doc['samplers'],old.doc['samplers'])
            slot=old.doc['images'][40]['bufferView'];ov=old.doc['bufferViews'][slot];nv=new.doc['bufferViews'][slot];start=ov['byteOffset'];oldend=(start+ov['byteLength']+3)//4*4;newend=(start+nv['byteLength']+3)//4*4;delta=newend-oldend
            a=binary(old.path);b=binary(new.path);self.assertEqual(a[:start],b[:start]);self.assertEqual(a[oldend:],b[newend:]);self.assertEqual(b[start+nv['byteLength']:newend],b'\0'*(newend-start-nv['byteLength']))
            norm=copy.deepcopy(new.doc);norm['nodes'][0]['extras'].pop('environment107')
            self.assertEqual(len(norm['bufferViews']),len(old.doc['bufferViews']))
            for i,v in enumerate(norm['bufferViews']):
                if i==slot:v['byteLength']=ov['byteLength']
                elif v.get('byteOffset',0)>=newend:v['byteOffset']-=delta
                self.assertEqual(v,old.doc['bufferViews'][i])
            norm['buffers'][0]['byteLength']-=delta;self.assertEqual(norm,old.doc)
            for i,im in enumerate(old.doc['images']):
                raw=bytes(new.view(im['bufferView'])[0]);image=Image.open(io.BytesIO(raw));image.load()
                if i!=40:self.assertEqual(raw,bytes(old.view(im['bufferView'])[0]))
            self.assertEqual(new.stats,old.stats);self.assertTrue(h.audit_tangent_basis(new)['passed'])

    def test_locked_sources_acceptedwindow_canonical14_and_stop(self):
        c=self.c
        for key in ('source_delivery','accepted_window','reference'):self.assertEqual(sha(c[key]),c[key+'_sha256'])
        for p,dig in json.loads(Path(c['source_delivery']).read_text())['sources'].items():self.assertEqual(sha(p),dig)
        for row in c['source_models']:self.assertEqual(sha(row['path']),row['sha256'])
        for row in json.loads(Path(c['accepted_window']).read_text())['models']:self.assertEqual(sha(row['path']),row['sha256'])
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),c['STOP_sha256']);can=json.loads((ROOT/'output/soviet-housing-video-exterior/review-64/final-review-64.json').read_text());self.assertEqual(len(can['protected_models']),14)
        for p,dig in can['protected_models'].items():self.assertEqual(sha(p),dig)
        for row in can['records']:self.assertEqual(sha(row['model']),row['model_sha256'])


if __name__=='__main__':
    suite=unittest.TestSuite([BelowSill107('test_bounded_below_sill_dark_value_without_changing_exterior_above')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(BelowSill107)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
