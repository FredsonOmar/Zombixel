"""104 tests local return finish, unchanged geometry and accepted history."""
from pathlib import Path
import copy,hashlib,io,json,runpy,sys,unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment104';RED='--baseline' in sys.argv
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:g=runpy.run_path(str(Path(__file__).with_name('test_panel96.py')))
finally:sys.argv=saved
h=g['h'];ids=g['ids'];arr=g['arr'];tri=g['tri'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


class Environment104(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=json.loads((OUT/'claim.json').read_text());cls.items=[]
        for row in cls.c['source_models']:
            old=h.Audit(Path(row['path']));new=h.Audit(Path(row['path']) if RED else OUT/'candidate'/row['case']/Path(row['path']).name)
            for a in (old,new):assert not a.run()['errors']
            cls.items.append((old,new))

    def test_local_material_and_exact_selected42triangles_not_other_floors(self):
        for old,new in self.items:
            found=[(mi,pi,p) for mi,m in enumerate(new.doc['meshes']) for pi,p in enumerate(m['primitives']) if new.doc['materials'][p['material']]['name']=='first_window_returns104_light_mineral'];self.assertEqual(len(found),1);mi,pi,q=found[0];self.assertEqual((mi,pi),(45,1));p=old.doc['meshes'][45]['primitives'][0];self.assertEqual(len(ids(old,p)),168);np.testing.assert_array_equal(ids(new,q),ids(old,p)[:42]);np.testing.assert_array_equal(ids(new,new.doc['meshes'][45]['primitives'][0]),ids(old,p)[42:]);self.assertEqual(q['attributes'],p['attributes']);np.testing.assert_array_equal(tri(new,q),tri(old,p)[:42]);t=tri(new,q);self.assertTrue((t[:,:,0]>6.8).all() and (t[:,:,0]<8.2).all());self.assertTrue((t[:,:,1]>3).all() and (t[:,:,1]<6.1).all())

    def test_local_color_texture_and_reused_fine_normal_no_emission(self):
        for old,new in self.items:
            mat=next(m for m in new.doc['materials'] if m['name']=='first_window_returns104_light_mineral');pbr=mat['pbrMetallicRoughness'];self.assertEqual(pbr['baseColorFactor'],[1,1,1,1]);self.assertEqual(pbr['roughnessFactor'],.96);self.assertEqual(pbr['metallicFactor'],0);self.assertNotIn('emissiveFactor',mat);self.assertNotIn('extensions',mat);self.assertEqual(pbr['baseColorTexture']['texCoord'],0)
            source=next(m for m in old.doc['materials'] if m['name']=='first_window_environment103_fine_stucco');normal=copy.deepcopy(source['normalTexture']);normal['scale']=.12;self.assertEqual(mat['normalTexture'],normal)
            tex=new.doc['textures'][pbr['baseColorTexture']['index']];sampler=new.doc['samplers'][tex['sampler']];self.assertEqual((sampler['wrapS'],sampler['wrapT']),(10497,10497));im=new.doc['images'][tex['source']];self.assertEqual(im['name'],'first_window_returns104_authored_color');image=Image.open(io.BytesIO(bytes(new.view(im['bufferView'])[0])));image.load();self.assertEqual(image.mode,'RGB');self.assertEqual(image.size,(512,512));a=np.asarray(image,dtype=float);np.testing.assert_allclose(a.mean(axis=(0,1)),(218,213,202),rtol=0,atol=.02);np.testing.assert_allclose(a.std(axis=(0,1)),(1.53,1.53,1.53),rtol=0,atol=.04)

    def test_full_geometry_acceptedleaves103wall_and_old_resources_preserved(self):
        for old,new in self.items:
            self.assertEqual(new.doc['materials'][:-1],old.doc['materials']);self.assertEqual(new.doc['images'][:-1],old.doc['images']);self.assertEqual(new.doc['textures'][:-1],old.doc['textures']);self.assertEqual(new.doc['samplers'][:-1],old.doc['samplers']);self.assertEqual(new.doc['accessors'][:len(old.doc['accessors'])],old.doc['accessors']);self.assertEqual(new.doc['bufferViews'][:len(old.doc['bufferViews'])],old.doc['bufferViews'])
            norm=copy.deepcopy(new.doc)
            for mi,m in enumerate(old.doc['meshes']):
                if mi!=45:self.assertEqual(new.doc['meshes'][mi],m)
            norm['meshes'][45]=copy.deepcopy(old.doc['meshes'][45]);norm['nodes'][0]['extras'].pop('environment104')
            for key in ('materials','images','textures','samplers','accessors','bufferViews','buffers'):norm[key]=copy.deepcopy(old.doc[key])
            self.assertEqual(norm,old.doc)
            for im in old.doc['images']:self.assertEqual(bytes(new.view(im['bufferView'])[0]),bytes(old.view(im['bufferView'])[0]))
            def binary(p):
                b=p.read_bytes();n=int.from_bytes(b[12:16],'little');return b[28+n:]
            self.assertEqual(binary(new.path)[:len(binary(old.path))],binary(old.path));self.assertEqual(new.stats['triangles'],old.stats['triangles']);self.assertEqual(new.stats['meshes'],old.stats['meshes']);self.assertEqual(new.stats['degenerate_triangles'],0);self.assertTrue(h.audit_tangent_basis(new)['passed'])

    def test_sources_approval_and_protected_models_stop(self):
        c=self.c
        for key in ('source_delivery','accepted_window','reference'):self.assertEqual(sha(c[key]),c[key+'_sha256'])
        for row in c['source_models']:self.assertEqual(sha(row['path']),row['sha256'])
        for p,dig in json.loads(Path(c['source_delivery']).read_text())['sources'].items():self.assertEqual(sha(p),dig)
        accepted=json.loads(Path(c['accepted_window']).read_text())
        for row in accepted['models']:self.assertEqual(sha(row['path']),row['sha256'])
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),c['STOP_sha256']);can=json.loads((ROOT/'output/soviet-housing-video-exterior/review-64/final-review-64.json').read_text())
        for p,dig in can['protected_models'].items():self.assertEqual(sha(p),dig)
        for row in can['records']:self.assertEqual(sha(row['model']),row['model_sha256'])


if __name__=='__main__':
    suite=unittest.TestSuite([Environment104('test_local_material_and_exact_selected42triangles_not_other_floors')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(Environment104)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
