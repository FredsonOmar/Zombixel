"""Final review-02 checks. Historical manifests remain historical, not weakened."""
import hashlib,importlib.util,io,json,sys,unittest
from pathlib import Path
from PIL import Image
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
SOURCE=Path(__file__).parent/'test_video.py'
spec=importlib.util.spec_from_file_location('video_base_checks',SOURCE);base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
OUT=ROOT/'output/soviet-housing-video-exterior';ROUND=OUT/'review-02';OLD=OUT/'previous-review-01/assets/environment_3d/soviet_housing'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def image_for(a,texture):
    source=a.doc['images'][a.doc['textures'][texture]['source']]
    im=Image.open(io.BytesIO(bytes(a.view(source['bufferView'])[0])));im.load();return im.convert('RGB')


class RefinedChecks(base.VideoExteriorChecks):
    def test_final_render_records_and_matched_cameras(self):
        old=json.loads((ROUND/'old/manifest.json').read_text());new=json.loads((ROUND/'final/new/manifest.json').read_text())
        self.assertEqual(old['renderer_source_sha256'],new['renderer_source_sha256']);self.assertEqual(old['baseline_bounds'],new['baseline_bounds'])
        before={r['variant']:r for r in old['records']};after={r['variant']:r for r in new['records']}
        for condition,a,_ in self.items:
            key='video_'+condition;r=after[key];self.assertEqual(sha(a.path),r['model_sha256']);self.assertEqual(sha(OLD/a.path.name),before[key]['model_sha256'])
            self.assertEqual({v['view'] for v in r['renders']},{'full','roof','entrada','sacadas'})
            views={v['view']:v for v in r['renders']}
            for previous in before[key]['renders']:
                for field in ('camera_xyz','target_xyz'):self.assertEqual(previous[field],views[previous['view']][field])
            for v in r['renders']+before[key]['renders']:
                self.assertEqual(sha(v['path']),v['sha256']);im=Image.open(v['path']);im.load()
        a,b=after.values()
        for va,vb in zip(a['renders'],b['renders']):
            self.assertEqual(va['view'],vb['view']);self.assertEqual(va['camera_xyz'],vb['camera_xyz']);self.assertEqual(va['target_xyz'],vb['target_xyz'])

    def test_exact_geometry_uv0_tangents_and_transforms_unchanged(self):
        for condition,a,_ in self.items:
            old=base.Audit(OLD/a.path.name);self.assertEqual(old.run()['errors'],[])
            self.assertEqual(a.doc['nodes'],old.doc['nodes']);self.assertEqual(len(a.doc['meshes']),len(old.doc['meshes']))
            for ma,mb in zip(a.doc['meshes'],old.doc['meshes']):
                self.assertEqual(ma['name'],mb['name']);self.assertEqual(len(ma['primitives']),len(mb['primitives']))
                for pa,pb in zip(ma['primitives'],mb['primitives']):
                    for k,index in pb['attributes'].items():self.assertEqual(a.accessor(pa['attributes'][k])[1],old.accessor(index)[1],(condition,ma['name'],k))
                    self.assertEqual(a.accessor(pa['indices'])[1],old.accessor(pb['indices'])[1]);self.assertEqual(pa['material'],pb['material'])
                    if ma['name'] in ('exposed_aggregate_facade','blue_green_entrance_metal'):self.assertIn('TEXCOORD_1',pa['attributes'])
                    else:self.assertEqual(pa['attributes'].keys(),pb['attributes'].keys())

    def test_nonrepeating_exposure_and_handle_wear_are_in_export(self):
        for condition,a,_ in self.items:
            materials={m['name']:m for m in a.doc['materials']}
            wall=materials['exposed_aggregate_facade'];door=materials['blue_green_entrance_metal']
            for m in (wall,door):
                pbr=m['pbrMetallicRoughness'];self.assertEqual(pbr['baseColorTexture']['texCoord'],1);self.assertNotIn('texCoord',m['normalTexture']);self.assertGreater(pbr['roughnessFactor'],.6)
            albedo=image_for(a,wall['pbrMetallicRoughness']['baseColorTexture']['index']);self.assertEqual(albedo.size,(8192,2048))
            # Same-height neighboring regions differ, not the old 1.3-unit periodic map.
            arr=np.asarray(albedo);self.assertGreater(np.abs(arr[:,800:1200].astype(float)-arr[:,1200:1600]).mean(),1)
            p=wall['pbrMetallicRoughness']['metallicRoughnessTexture'];rough=image_for(a,p['index']);lo,hi=rough.getchannel('G').getextrema();self.assertGreaterEqual(lo/255*wall['pbrMetallicRoughness']['roughnessFactor'],.8)
            paint=image_for(a,door['pbrMetallicRoughness']['baseColorTexture']['index']);self.assertEqual(paint.size,(3072,2048))
            # Exported door atlas has a unique contact patch at known model handle.
            self.assertNotEqual(paint.crop((550,900,730,1180)).tobytes(),paint.crop((210,900,390,1180)).tobytes())


if __name__=='__main__':unittest.main(verbosity=2)
