"""Correct the rejected regular repair frames; offline resource checks only."""
import importlib.util,json,io,unittest
from pathlib import Path
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('fidelity04_baseline_checks',Path(__file__).with_name('test_fidelity04.py'))
checks=importlib.util.module_from_spec(spec);spec.loader.exec_module(checks)
helper=checks.helper
ROUND=ROOT/'output/soviet-housing-video-exterior/review-04'
class FidelityCorrectionChecks(checks.FidelityChecks):
    def test_repair_rings_do_not_cap_aperture(self):
        # Replace the prior geometry-specific promise: those projecting rings
        # were visually incorrect. The preserved rejected GLB must fail this.
        for c,a,r in self.items:
            repairs=helper.geometry(a,{'local_mortar_repairs'})
            for bay in (10,11,12):
                for f in (1,2,3,4):
                    x=-25.5+bay*3;y=.55+f*2.7
                    for dx,dy in ((-.66,1.4),(.66,1.4),(0,.52),(0,2.43)):
                        self.assertFalse(helper.ray((x+dx,y+dy,4.7),(0,0,-1),repairs),(c,bay,f,dx,dy))
    def test_broad_repairs_live_in_wall_atlas_not_new_frames(self):
        for c,a,r in self.items:
            mat=next(m for m in a.doc['materials'] if m['name']=='exposed_aggregate_facade')
            self.assertEqual(mat['extras'].get('repair_treatment'),'irregular flush seam bands in base-color atlas, no raised window rings')
            tex=mat['pbrMetallicRoughness']['baseColorTexture'];self.assertEqual(tex['texCoord'],1)
            src=a.doc['images'][a.doc['textures'][tex['index']]['source']]
            im=Image.open(io.BytesIO(bytes(a.view(src['bufferView'])[0])));im.load()
            pixels=np.asarray(im,dtype=np.float32)
            def patch(x,y):
                col=round((x+27)/72*im.width);row=round((16.1-y)/16.1*im.height)
                return pixels[row-2:row+3,col-2:col+3].mean(axis=(0,1))
            # Bands should be visibly less chromatic than the aggregate field.
            band=patch(6,7);field=patch(6.6,7)
            self.assertGreater(field[0]-field[2],band[0]-band[2]+5)
    def test_renders_current_hashes_and_baseline02_cameras(self):
        doc=json.loads((ROUND/'final-parent/manifest.json').read_text())
        old=json.loads((ROUND/'baseline-review03/output/soviet-housing-video-exterior/review-03/final/manifest.json').read_text())
        before={r['variant']:r for r in old['records']};after={r['variant']:r for r in doc['records']}
        for c,a,r in self.items:
            key='video_'+c;record=after[key];self.assertEqual(record['model_sha256'],checks.sha(a.path))
            views={v['view']:v for v in record['renders']};self.assertEqual(set(views),{'full','roof','entrada','sacadas','hero_vertical'})
            for v in record['renders']:
                self.assertEqual(checks.sha(v['path']),v['sha256']);im=Image.open(v['path']);im.load()
                self.assertEqual(im.size,(576,1024) if v['view']=='hero_vertical' else (1200,760))
            for v in before[key]['renders']:
                for field in ('camera_xyz','target_xyz','lens_mm'):self.assertEqual(v[field],views[v['view']][field])
if __name__=='__main__':unittest.main(verbosity=2)
