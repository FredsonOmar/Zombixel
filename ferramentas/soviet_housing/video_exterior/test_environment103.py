"""103 local color-only split, exact geometry/material history and grain checks."""
from pathlib import Path
import copy,hashlib,io,json,runpy,sys,unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment103';RED='--baseline' in sys.argv
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:h0=runpy.run_path(str(Path(__file__).with_name('test_panel96.py')))
finally:sys.argv=saved
h=h0['h'];arr=h0['arr'];ids=h0['ids'];tri=h0['tri'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
SELECTED=[6600,6601,6626,6627,6680,6681,6782,6783,6784,6785,6786,6787,6789,6791,6804,6805,6806,6807,6808,6809,6811,6813,6822,6823,6824,6825,6827,6829,6834,6835,6837,6839,6852,6853,6874,6875,6892,6893]


class Environment103(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=json.loads((OUT/'claim.json').read_text());cls.items=[]
        for row in cls.c['source_models']:
            old=h.Audit(Path(row['path']));new=h.Audit(Path(row['path']) if RED else OUT/'candidate'/row['case']/Path(row['path']).name)
            for a in (old,new):assert not a.run()['errors']
            cls.items.append((old,new))

    def test_new_local_material_only_on_expected_front_faces(self):
        for old,new in self.items:
            found=[(mi,pi,p) for mi,m in enumerate(new.doc['meshes']) for pi,p in enumerate(m['primitives']) if new.doc['materials'][p['material']]['name']=='first_window_environment103_fine_stucco'];self.assertEqual(len(found),1)
            mi,pi,q=found[0];self.assertEqual((mi,pi),(1,1));self.assertEqual(len(ids(new,q)),38);p=old.doc['meshes'][1]['primitives'][0];oldix=ids(old,p);np.testing.assert_array_equal(ids(new,q),oldix[SELECTED]);mask=np.ones(len(oldix),bool);mask[SELECTED]=False;np.testing.assert_array_equal(ids(new,new.doc['meshes'][1]['primitives'][0]),oldix[mask])
            for key in p['attributes']:self.assertEqual(q['attributes'][key],p['attributes'][key])
            self.assertEqual(set(q['attributes'])-set(p['attributes']),{'TEXCOORD_2'});t=tri(new,q);uv=arr(new,q,'TEXCOORD_2')[ids(new,q)];np.testing.assert_allclose(uv[:,:,0],(t[:,:,0].astype(float)-6)/3,rtol=0,atol=1e-7);np.testing.assert_allclose(uv[:,:,1],(5.95-t[:,:,1].astype(float))/2.7,rtol=0,atol=1e-7)
            self.assertTrue((t[:,:,2]>=4.497-1e-6).all());self.assertTrue((t[:,:,0]>=6-1e-6).all() and (t[:,:,0]<=9+1e-6).all())
            original=old.doc['materials'][p['material']];material=copy.deepcopy(new.doc['materials'][q['material']]);self.assertEqual(material['normalTexture']['texCoord'],0);self.assertEqual(material['normalTexture']['scale'],1);self.assertEqual(material['pbrMetallicRoughness']['metallicRoughnessTexture'],original['pbrMetallicRoughness']['metallicRoughnessTexture']);self.assertEqual(material['pbrMetallicRoughness']['baseColorTexture']['texCoord'],2);material['name']=original['name'];material['extras']=original['extras'];material['normalTexture']=original['normalTexture'];material['pbrMetallicRoughness']['baseColorTexture']=original['pbrMetallicRoughness']['baseColorTexture'];self.assertEqual(material,original)

    def test_all_old_geometry_and_resources_exact_including_accepted_leaves(self):
        for old,new in self.items:
            norm=copy.deepcopy(new.doc)
            for mi,m in enumerate(old.doc['meshes']):
                if mi!=1:self.assertEqual(new.doc['meshes'][mi],m)
            norm['meshes'][1]=copy.deepcopy(old.doc['meshes'][1]);norm['nodes'][0]['extras'].pop('environment103')
            for key in ('materials','images','textures','samplers','accessors','bufferViews','buffers'):norm[key]=copy.deepcopy(old.doc[key])
            self.assertEqual(norm,old.doc);self.assertEqual(new.doc['materials'][:-1],old.doc['materials']);self.assertEqual(new.doc['images'][:-2],old.doc['images']);self.assertEqual(new.doc['accessors'][:len(old.doc['accessors'])],old.doc['accessors']);self.assertEqual(new.doc['bufferViews'][:len(old.doc['bufferViews'])],old.doc['bufferViews'])
            for image in old.doc['images']:self.assertEqual(bytes(new.view(image['bufferView'])[0]),bytes(old.view(image['bufferView'])[0]))
            def binary(p):
                b=p.read_bytes();size=int.from_bytes(b[12:16],'little');return b[28+size:]
            self.assertEqual(binary(new.path)[:len(binary(old.path))],binary(old.path));self.assertEqual(new.stats['triangles'],old.stats['triangles']);self.assertEqual(len(new.doc['meshes']),len(old.doc['meshes']));self.assertTrue(h.audit_tangent_basis(new)['passed']);self.assertEqual(new.stats['degenerate_triangles'],0)

    def test_actual_atlas_decode_fine_variation_and_restrained_lowfrequency(self):
        for old,new in self.items:
            self.assertEqual(len(new.doc['images']),42);im=new.doc['images'][-2];self.assertEqual(im['name'],'first_window_environment103_authored_albedo');data=bytes(new.view(im['bufferView'])[0]);image=Image.open(io.BytesIO(data));image.load();self.assertEqual(image.size,(1024,1024));self.assertEqual(image.mode,'RGB');a=np.asarray(image,dtype=float);core=a[100:924,100:924];mean=core.mean(axis=(0,1));self.assertTrue(((mean>[145,135,114])&(mean<[155,147,128])).all());self.assertGreater(float(core.std(axis=(0,1)).mean()),1.5);self.assertLess(float(core.std(axis=(0,1)).mean()),8)
            grey=core.mean(axis=2);coarse=np.asarray(Image.fromarray(grey.astype(np.float32)).resize((16,16),Image.Resampling.BOX));self.assertLess(float(coarse.std()),3)
            # Transition matches the source atlas sample near all four texture borders.
            before=old.doc['images'][4];raw=bytes(old.view(before['bufferView'])[0]);src=Image.open(io.BytesIO(raw));src.load();s=np.asarray(src,dtype=float);yy,xx=np.mgrid[0:1024,0:1024];x=6+3*(xx+.5)/1024;y=5.95-2.7*(yy+.5)/1024;fx=(x+27)/72*src.width-.5;fy=(16.1-y)/16.1*src.height-.5;ix=fx.astype(int);iy=fy.astype(int);dx=fx-ix;dy=fy-iy;b=s[iy,ix]*(1-dx[:,:,None])*(1-dy[:,:,None])+s[iy,ix+1]*dx[:,:,None]*(1-dy[:,:,None])+s[iy+1,ix]*(1-dx[:,:,None])*dy[:,:,None]+s[iy+1,ix+1]*dx[:,:,None]*dy[:,:,None]
            boundary=(xx==0)|(xx==1023)|(yy==0)|(yy==1023);self.assertLessEqual(float(np.max(np.abs(a[boundary]-np.rint(b[boundary])))),1)

    def test_fine_normal_resource_is_unit_forward_repeat_and_consumed_locally(self):
        for old,new in self.items:
            p=new.doc['meshes'][1]['primitives'][1];mat=new.doc['materials'][p['material']];tex=new.doc['textures'][mat['normalTexture']['index']];sampler=new.doc['samplers'][tex['sampler']];self.assertEqual((sampler['wrapS'],sampler['wrapT']),(10497,10497));im=new.doc['images'][tex['source']];self.assertEqual(im['name'],'first_window_environment103_authored_normal');image=Image.open(io.BytesIO(bytes(new.view(im['bufferView'])[0])));image.load();self.assertEqual(image.size,(1024,1024));n=np.asarray(image,dtype=float)/255*2-1;self.assertTrue((n[:,:,2]>.85).all());self.assertLess(float(np.max(np.abs(np.linalg.norm(n,axis=2)-1))),.008);self.assertGreater(float(n[:,:,:2].std()),.03);self.assertLess(float(n[:,:,:2].std()),.20)

    def test_source_hashes_locks_and_canonical_models(self):
        for key in ('source_delivery','accepted_window','reference'):self.assertEqual(sha(self.c[key]),self.c[key+'_sha256'])
        for row in self.c['source_models']:self.assertEqual(sha(row['path']),row['sha256'])
        for p,dig in json.loads(Path(self.c['source_delivery']).read_text())['sources'].items():self.assertEqual(sha(p),dig)
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),self.c['STOP_sha256']);can=json.loads((ROOT/'output/soviet-housing-video-exterior/review-64/final-review-64.json').read_text())
        for p,dig in can['protected_models'].items():self.assertEqual(sha(p),dig)
        for row in can['records']:self.assertEqual(sha(row['model']),row['model_sha256'])


if __name__=='__main__':
    suite=unittest.TestSuite([Environment103('test_new_local_material_only_on_expected_front_faces')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(Environment103)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
