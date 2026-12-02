"""112 independent footprint/ratio/mean/UV/preservation, shared raster oracle labelled."""
from pathlib import Path
import copy,hashlib,io,json,runpy,sys,unittest
from unittest.mock import patch
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment112';RED='--baseline' in sys.argv
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:g=runpy.run_path(str(Path(__file__).with_name('test_panel96.py')))
finally:sys.argv=saved
h=g['h'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def raster(a):
    im=Image.open(io.BytesIO(bytes(a.view(a.doc['images'][40]['bufferView'])[0])));im.load();assert im.mode=='RGB' and im.size==(1024,1024);return im


def binary(p):
    b=p.read_bytes();n=int.from_bytes(b[12:16],'little');assert len(b)%4==0;return b[28+n:]


class CoarseContrast112(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=json.loads((OUT/'claim.json').read_text());cls.items=[]
        for row in cls.c['source_models']:
            old=h.Audit(Path(row['path']));new=h.Audit(Path(row['path']) if RED else OUT/'candidate'/row['case']/Path(row['path']).name)
            for a in (old,new):assert not a.run()['errors']
            cls.items.append((old,new))

    def test_bounded_contrast_mean_chromaticity_and_below_sill_preserved(self):
        x=6+3*(np.arange(1024)[None,:]+.5)/1024;y=5.95-2.7*(np.arange(1024)[:,None]+.5)/1024;allowed=(x>6.18)&(x<8.82)&(y>4.10)&(y<5.77)
        for old,new in self.items:
            a=np.asarray(raster(old),float);b=np.asarray(raster(new),float);changed=np.any(a!=b,axis=2);self.assertGreater(int(changed.sum()),20000);self.assertFalse(changed[~allowed].any());self.assertLess(float(np.max(np.abs(b.mean(axis=(0,1))-a.mean(axis=(0,1))))),.6);ratio=b[allowed]/a[allowed];self.assertGreater(float(ratio.min()),.795);self.assertLess(float(ratio.max()),1.205);self.assertGreater(int(np.any(b>a,axis=2).sum()),10000);self.assertGreater(int(np.any(b<a,axis=2).sum()),10000);self.assertLess(float(np.max(ratio.max(axis=1)-ratio.min(axis=1))),.025)

    def test_shared_source_oracle_and_normal_alignment_uv_formula(self):
        layers=runpy.run_path(str(Path(__file__).with_name('surface_environment112.py')))['layers']
        for old,new in self.items:
            expected,gain,allowed=layers(raster(old));self.assertTrue(np.array_equal(np.asarray(expected),np.asarray(raster(new))));self.assertTrue((gain[~allowed]==1).all());self.assertLess(float(gain.min()),.90);self.assertGreater(float(gain.max()),1.10)
            p=new.doc['meshes'][1]['primitives'][1];ii=g['ids'](new,p);v=g['arr'](new,p,'TEXCOORD_2')[ii];uv=g['arr'](new,p,'TEXCOORD_0')[ii];expected=np.stack((3+1.5*v[:,:,0],2.975-1.35*v[:,:,1]),axis=2);self.assertLess(float(np.max(np.abs(expected-uv))),4e-7)
            self.assertEqual(new.doc['materials'][74]['normalTexture'],{'index':43,'texCoord':0,'scale':1.0});self.assertEqual([(i,j) for i,m in enumerate(new.doc['meshes']) for j,p in enumerate(m['primitives']) if p['material']==74],[(1,1)])

    def test_every_geometry_shader_normal_otherimage_and_binaryoutsideimage_exact(self):
        for old,new in self.items:
            self.assertEqual(new.doc['meshes'],old.doc['meshes']);self.assertEqual(new.doc['accessors'],old.doc['accessors']);self.assertEqual(new.doc['materials'],old.doc['materials']);self.assertEqual(new.doc['images'],old.doc['images']);self.assertEqual(new.doc['textures'],old.doc['textures']);self.assertEqual(new.doc['samplers'],old.doc['samplers'])
            slot=old.doc['images'][40]['bufferView'];ov=old.doc['bufferViews'][slot];nv=new.doc['bufferViews'][slot];start=ov['byteOffset'];oldend=(start+ov['byteLength']+3)//4*4;newend=(start+nv['byteLength']+3)//4*4;delta=newend-oldend;a=binary(old.path);b=binary(new.path);self.assertEqual(a[:start],b[:start]);self.assertEqual(a[oldend:],b[newend:]);self.assertEqual(b[start+nv['byteLength']:newend],b'\0'*(newend-start-nv['byteLength']));norm=copy.deepcopy(new.doc);norm['nodes'][0]['extras'].pop('environment112');self.assertEqual(len(norm['bufferViews']),len(old.doc['bufferViews']))
            for i,v in enumerate(norm['bufferViews']):
                if i==slot:v['byteLength']=ov['byteLength']
                elif v.get('byteOffset',0)>=newend:v['byteOffset']-=delta
                self.assertEqual(v,old.doc['bufferViews'][i])
            norm['buffers'][0]['byteLength']-=delta;self.assertEqual(norm,old.doc)
            for i,im in enumerate(old.doc['images']):
                raw=bytes(new.view(im['bufferView'])[0]);image=Image.open(io.BytesIO(raw));image.load()
                if i!=40:self.assertEqual(raw,bytes(old.view(im['bufferView'])[0]))
            self.assertEqual(new.stats,old.stats);self.assertTrue(h.audit_tangent_basis(new)['passed'])

    def test_render_controls_only_model_and_output_differ_with_same_lighting_per_pair(self):
        oldmodel=next(row for row in self.c['source_models'] if row['case']=='closed');newmodel=OUT/'candidate/closed'/Path(oldmodel['path']).name
        RGB="    scene.world.node_tree.links.new(sky.outputs['Color'],background.inputs['Color'])"
        BW="    sky_bw=scene.world.node_tree.nodes.new('ShaderNodeRGBToBW')\n    scene.world.node_tree.links.new(sky.outputs['Color'],sky_bw.inputs[0])\n    scene.world.node_tree.links.new(sky_bw.outputs[0],background.inputs['Color'])"
        for mode in ('neutral-grain','neutral-general','original-grain'):
            folder=OUT/('capture-'+mode);m=json.loads((folder/'manifest.json').read_text());self.assertEqual(m['record']['model_sha256'],sha(newmodel));self.assertEqual(m['adapter_sha256'],sha(Path(__file__).with_name('render_contrast112.py')));self.assertTrue(m['exact_control_except_model_output_and_declared_sky_variant']);self.assertEqual(sha(m['expanded_core']),m['expanded_core_sha256']);self.assertEqual(sha(m['frozen_control_core']),m['frozen_control_core_sha256']);self.assertEqual(sha(m['frozen_control_manifest']),m['frozen_control_manifest_sha256']);base=json.loads(Path(m['frozen_control_manifest']).read_text());source=Path(m['expanded_core']).read_text();oldout='OUT = Path(%r)'%str(Path(m['frozen_control_core']).parent);newout='OUT = Path(%r)'%str(folder);oldpath="path = Path(%r) / ('bloco_baixo_' + variant + '.glb')"%str(Path(oldmodel['path']).parent);newpath="path = Path(%r) / ('bloco_baixo_' + variant + '.glb')"%str(newmodel.parent);normalized=source.replace(newout,oldout,1).replace(newpath,oldpath,1)
            if mode=='original-grain':normalized=normalized.replace(RGB,BW,1)
            self.assertEqual(normalized,Path(m['frozen_control_core']).read_text());self.assertEqual(m['observed_background_input_node'],'ShaderNodeTexSky' if mode=='original-grain' else 'ShaderNodeRGBToBW');self.assertEqual(m['samples'],24);self.assertAlmostEqual(m['world_strength'],.25,delta=1e-7);self.assertAlmostEqual(m['exposure'],-.35,delta=1e-6);self.assertEqual({r['view'] for r in m['record']['renders']},{r['view'] for r in base['record']['renders']});self.assertEqual(len(m['record']['renders']),1)
            for row in m['record']['renders']:
                before=next(r for r in base['record']['renders'] if r['view']==row['view']);self.assertEqual(row['camera_xyz'],before['camera_xyz']);self.assertEqual(row['target_xyz'],before['target_xyz']);self.assertEqual(sha(row['path']),row['sha256'])
                with Image.open(row['path']) as im:im.load();self.assertEqual(im.size,(1200,900));self.assertGreater(float(np.std(np.asarray(im.convert('RGB')))),10)

    def test_builder_rejects_empty_missing_or_changed_dependency_before_any_write(self):
        module=runpy.run_path(str(Path(__file__).with_name('build_environment112.py')));claimpath=OUT/'claim.json';original_read=Path.read_text;helper=Path(__file__).with_name('build_patina79.py').resolve()
        for case in ('empty','missinghelper','changedhelper'):
            c=copy.deepcopy(self.c)
            if case=='empty':c['recipe_dependencies']={}
            else:
                key=next(k for k in c['recipe_dependencies'] if Path(k).resolve()==helper)
                if case=='missinghelper':c['recipe_dependencies'].pop(key)
                else:c['recipe_dependencies'][key]='0'*64
            target=OUT/('no-write-guard-'+case);self.assertFalse(target.exists())
            def read(path,*a,**kw):return json.dumps(c) if path.resolve()==claimpath.resolve() else original_read(path,*a,**kw)
            with patch.object(Path,'read_text',read),patch.dict('os.environ',{'ENVIRONMENT112_OUT':str(target)}):
                with self.assertRaisesRegex(AssertionError,'Recipe dependency changed' if case=='changedhelper' else 'Missing recipe dependencies'):module['main']()
            self.assertFalse(target.exists())

    def test_locked_sources_approvedwindow_canonical14_and_stop(self):
        c=self.c
        for k in ('source_delivery','accepted_window','reference'):self.assertEqual(sha(c[k]),c[k+'_sha256'])
        for p,dig in json.loads(Path(c['source_delivery']).read_text())['sources'].items():self.assertEqual(sha(p),dig)
        required={Path(__file__).with_name(n).resolve() for n in ('build_environment112.py','build_patina79.py','surface_environment112.py','surface_environment110.py')};self.assertTrue(required.issubset({Path(p).resolve() for p in c['recipe_dependencies']}))
        for p,dig in c['recipe_dependencies'].items():self.assertEqual(sha(p),dig)
        for row in c['source_models']:self.assertEqual(sha(row['path']),row['sha256'])
        for row in json.loads(Path(c['accepted_window']).read_text())['models']:self.assertEqual(sha(row['path']),row['sha256'])
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),c['STOP_sha256']);can=json.loads((ROOT/'output/soviet-housing-video-exterior/review-64/final-review-64.json').read_text());self.assertEqual(len(can['protected_models']),14)
        for p,dig in can['protected_models'].items():self.assertEqual(sha(p),dig)
        for row in can['records']:self.assertEqual(sha(row['model']),row['model_sha256'])


if __name__=='__main__':
    suite=unittest.TestSuite([CoarseContrast112('test_bounded_contrast_mean_chromaticity_and_below_sill_preserved')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(CoarseContrast112)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
