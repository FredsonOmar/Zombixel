"""127 isolated material sample QA; no engine/gameplay or appearance approval."""
from pathlib import Path
import hashlib,io,json,runpy,sys,unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment127';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();RED='--baseline' in sys.argv
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:g=runpy.run_path(str(Path(__file__).with_name('test_panel96.py')))
finally:sys.argv=saved
h=g['h']


def arr(a,p,k):return np.asarray(a.accessor(p['attributes'][k])[1],dtype=float)


class Patch127(unittest.TestCase):
    def test_new_isolated_sample_identity_instead_of_full_building(self):
        if RED:
            c=json.loads((OUT/'claim.json').read_text());rd=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')))['read'];d,_=rd(c['baseline_model']);self.assertEqual(len(d['meshes']),1);return
        m=json.loads((OUT/'samples/manifest.json').read_text());self.assertEqual([x['case'] for x in m['samples']],['control125','candidate127'])
        for row in m['samples']:
            a=h.Audit(Path(row['path']));self.assertFalse(a.run()['errors']);self.assertEqual(len(a.doc['meshes']),1);self.assertEqual(a.doc['meshes'][0]['name'],row['case']);self.assertEqual(len(a.doc['materials']),1);self.assertEqual(len(a.doc['images']),3)

    def test_same_material_and_exact_image_payloads_from_source(self):
        m=json.loads((OUT/'samples/manifest.json').read_text());audits=[]
        for row in m['samples']:
            a=h.Audit(Path(row['path']));self.assertFalse(a.run()['errors']);self.assertEqual(sha(row['path']),row['sha256']);audits.append(a)
        self.assertEqual(audits[0].doc['materials'],audits[1].doc['materials']);self.assertEqual(audits[0].doc['textures'],audits[1].doc['textures']);c=json.loads((OUT/'claim.json').read_text());rd=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')))['read'];src,blob=rd(c['baseline_model']);mat=src['materials'][77];tex=sorted({mat['pbrMetallicRoughness']['baseColorTexture']['index'],mat['pbrMetallicRoughness']['metallicRoughnessTexture']['index'],mat['normalTexture']['index']})
        for a in audits:
            for j,ti in enumerate(tex):
                old=src['images'][src['textures'][ti]['source']];v=src['bufferViews'][old['bufferView']];payload=blob[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']];self.assertEqual(bytes(a.view(a.doc['images'][j]['bufferView'])[0]),payload)
                with Image.open(io.BytesIO(payload)) as im:im.load()

    def test_geometry_height_support_winding_unit_normal_tangent_UV(self):
        m=json.loads((OUT/'samples/manifest.json').read_text())
        for row in m['samples']:
            a=h.Audit(Path(row['path']));self.assertFalse(a.run()['errors']);p=a.doc['meshes'][0]['primitives'][0];pos=arr(a,p,'POSITION');n=arr(a,p,'NORMAL');t=arr(a,p,'TANGENT');uv=arr(a,p,'TEXCOORD_0');ids=np.asarray(a.accessor(p['indices'])[1]).reshape(-1,3);tri=pos[ids];self.assertGreaterEqual(float(pos[:,0].min()),8.18-1e-6);self.assertLessEqual(float(pos[:,0].max()),8.78+1e-6);self.assertGreaterEqual(float(pos[:,1].min()),4.38-1e-6);self.assertLessEqual(float(pos[:,1].max()),4.98+1e-6);self.assertGreaterEqual(float(pos[:,2].min()),4.4997);self.assertLess(float(pos[:,2].max()),4.516);self.assertLess(float(np.abs(np.linalg.norm(n,axis=1)-1).max()),2e-6);self.assertLess(float(np.abs(np.linalg.norm(t[:,:3],axis=1)-1).max()),2e-6);self.assertLess(float(np.abs(np.sum(n*t[:,:3],axis=1)).max()),2e-6)
            e1=tri[:,1]-tri[:,0];e2=tri[:,2]-tri[:,0];face=np.cross(e1,e2);self.assertTrue(np.all(face[:,2]>0));self.assertTrue(np.all(np.sum(face[:,None,:]*n[ids],axis=2)>0));d1=uv[ids[:,1]]-uv[ids[:,0]];d2=uv[ids[:,2]]-uv[ids[:,0]];det=d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0];self.assertTrue(np.all(det>0));gt=(e1*d2[:,1,None]-e2*d1[:,1,None])/det[:,None];gb=(e2*d1[:,0,None]-e1*d2[:,0,None])/det[:,None];proj=gt[:,None,:]-n[ids]*np.sum(n[ids]*gt[:,None,:],axis=2)[:,:,None];proj/=np.linalg.norm(proj,axis=2)[:,:,None];self.assertGreater(float(np.sum(proj*t[ids,:3],axis=2).min()),.99999);self.assertTrue(np.all(np.sum(np.cross(n[ids],t[ids,:3])*gb[:,None,:],axis=2)*t[ids,3]>0));self.assertEqual(a.stats['degenerate_triangles'],0)

    def test_sources_variation120_baseline_and_STOP_preserved(self):
        c=json.loads((OUT/'claim.json').read_text())
        for k in ('baseline_delivery','baseline_model','reference','variation120'):self.assertEqual(sha(c[k]),c[k+'_sha256'])
        for p,v in c['recipe_dependencies'].items():self.assertEqual(sha(p),v)
        for m in json.loads(Path(c['variation120']).read_text())['models_preserved']:self.assertEqual(sha(m['path']),m['sha256'])
        latest=json.loads(Path(c['latest_trial']).read_text());self.assertEqual(sha(c['latest_trial']),c['latest_trial_sha256'])
        for p,v in latest['sources'].items():self.assertEqual(sha(p),v)
        for m in latest['models']:self.assertEqual(sha(m['path']),m['sha256'])
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),c['STOP_sha256'])

    def test_actual_both_sample_renders_identical_presentation(self):
        rows=[]
        for case in ('control125','candidate127'):
            p=OUT/('capture-'+case)/'manifest.json';m=json.loads(p.read_text());self.assertEqual(sha(m['model']),m['model_sha256']);self.assertEqual(sha(m['render']),m['render_sha256']);self.assertEqual(sha(Path(__file__).with_name('render_patch127.py')),m['adapter_sha256']);self.assertAlmostEqual(m['normal_strength'],1.65,delta=1e-6)
            with Image.open(m['render']) as im:im.load();self.assertEqual(im.size,(1000,1000));self.assertGreater(float(np.asarray(im).std()),10)
            rows.append(m)
        self.assertEqual(rows[0]['scene'],rows[1]['scene'])


if __name__=='__main__':
    names=['test_new_isolated_sample_identity_instead_of_full_building'] if RED else [n for n in unittest.defaultTestLoader.getTestCaseNames(Patch127) if not ('--resources' in sys.argv and 'sample_renders' in n)];sys.exit(not unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(Patch127(n) for n in names)).wasSuccessful())
