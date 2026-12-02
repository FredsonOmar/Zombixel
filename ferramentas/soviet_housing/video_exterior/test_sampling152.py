"""152 geometry/resource checks independent of producer subdivision implementation."""
from pathlib import Path
from functools import lru_cache
import copy,hashlib,io,json,os,runpy,sys,unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];T=Path(__file__).parent;OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment152';RED='--baseline' in sys.argv;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:legacy=runpy.run_path(str(T/'test_compound149.py'));h=legacy['h']
finally:sys.argv=saved
rd=runpy.run_path(str(T/'build_bulb81.py'))['read']


def attr(a,key):return np.asarray(a.accessor(a.doc['meshes'][0]['primitives'][0]['attributes'][key])[1])


@lru_cache(None)
def pair():
    c=json.loads((OUT/'claim.json').read_text());c.update(json.loads((OUT/'sampling-trial152.json').read_text()));m=json.loads((OUT/'sample/manifest.json').read_text());models=[h.Audit(Path(row['path'])) for row in m['samples']]
    for a in models:q=a.run();assert not q['errors'],q['errors']
    return models[0],models[1],c,m


class Sampling152(unittest.TestCase):
    def test_analytical_surface_not_only_subdivision(self):
        if RED:
            with np.load(json.loads((OUT/'claim.json').read_text())['source_fields'],allow_pickle=False) as f:a=f['candidate'].copy();b=a.copy()
        else:
            with np.load(OUT/'sample/sampling-fields152.npz',allow_pickle=False) as f:a=f['control'].copy();b=f['candidate'].copy()
        dz=b[:,:,2].astype(float)-a[:,:,2];self.assertGreater(float(abs(dz).max()),1e-6);self.assertGreater(np.count_nonzero(dz),1500);self.assertLess(float(abs(dz).max()),.004)

    def test_triangle_midpoint_control_and_old_anchors(self):
        a,b,c,m=pair()
        with np.load(m['fields'],allow_pickle=False) as f:s=f['source'];u=f['control'];v=f['candidate'];macro=f['macro'];base=4.5+f['substrate'].astype(float);expected=(base+.45*(f['height'].astype(float)-base)+macro).astype('<f4');self.assertTrue(np.array_equal(expected,v[:,:,2]));self.assertEqual(u.shape,(641,641,3));self.assertTrue(np.array_equal(u[::2,::2],s));self.assertTrue(np.array_equal(v[::2,::2],s));self.assertTrue(np.array_equal(u[:,:,:2],v[:,:,:2]));self.assertTrue(np.array_equal(u[::2,1::2],((s[:,:-1].astype(float)+s[:,1:])*.5).astype('<f4')));self.assertTrue(np.array_equal(u[1::2,::2],((s[:-1,:].astype(float)+s[1:,:])*.5).astype('<f4')));self.assertTrue(np.array_equal(u[1::2,1::2],((s[:-1,:-1].astype(float)+s[1:,1:])*.5).astype('<f4')))
        with np.load(c['source_fields'],allow_pickle=False) as original:
            self.assertEqual(macro.dtype,original['macro'].dtype);self.assertTrue(np.array_equal(macro[::2,::2],original['macro']))
        for model,grid in [(a,u),(b,v)]:
            pos=attr(model,'POSITION');i=np.rint((pos[:,:2].astype(float)-[c['tile_bounds'][0],c['tile_bounds'][2]])/.0001875).astype(int);self.assertTrue(np.array_equal(pos,grid[i[:,1],i[:,0]]));self.assertEqual(model.stats['triangles'],819200);self.assertEqual(model.stats['degenerate_triangles'],0)
        for key in ('TEXCOORD_0','TEXCOORD_1','TEXCOORD_2','TEXCOORD_3'):self.assertTrue(np.array_equal(attr(a,key),attr(b,key)))

    def test_preserved_document_old_binary_prefix_and_images(self):
        a,b,c,m=pair();od,ob=rd(c['source_model'])
        for model,row in zip((a,b),m['samples']):
            nd,nb=rd(row['path']);self.assertEqual(nb[:len(ob)],ob);d=copy.deepcopy(nd);record=d['asset']['extras'].pop('sampling152');self.assertEqual(record['source_model_sha256'],sha(c['source_model']));self.assertEqual(record['trial_sha256'],sha(OUT/'sampling-trial152.json'));self.assertEqual(record['case'],row['case']);self.assertEqual(d['accessors'][:len(od['accessors'])],od['accessors']);self.assertEqual(d['bufferViews'][:len(od['bufferViews'])],od['bufferViews']);d['accessors']=od['accessors'];d['bufferViews']=od['bufferViews'];d['buffers']=od['buffers'];d['meshes']=od['meshes'];self.assertEqual(d,od)
            for im in nd['images']:
                view=nd['bufferViews'][im['bufferView']];start=view.get('byteOffset',0)
                with Image.open(io.BytesIO(nb[start:start+view['byteLength']])) as image:image.load()

    def test_frozen_sources_selected_variants_and_hashes(self):
        _,_,c,m=pair()
        for p,v in c['frozen_inputs'].items():self.assertEqual(sha(p),v,p)
        for p,v in c['protected_models'].items():self.assertEqual(sha(p),v,p)
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),c['STOP_sha256']);selection=json.loads((ROOT/'docs/main/references/soviet-buildings/selected-plaster-variants.json').read_text());self.assertEqual(selection['selected_count'],33);self.assertEqual(selection['pending'][0]['requested'],'124-02')
        for k in ('selected_model_evidence','selected_image_evidence'):
            for p,v in selection[k].items():self.assertEqual(sha(p),v,p)
        for row in m['samples']:self.assertEqual(sha(row['path']),row['sha256'])
        for key,path in [('generator_sha256',T/'build_sampling152.py'),('surface_sha256',T/'surface_sampling152.py'),('claim_sha256',OUT/'claim.json'),('trial_config_sha256',OUT/'sampling-trial152.json'),('fields_sha256',Path(m['fields']))]:self.assertEqual(sha(path),m[key])

    def test_native_pair_same_scene_PBR_and_frame(self):
        _,_,c,m=pair();old=json.loads(Path(c['source_capture']).read_text())
        for row in m['samples']:
            folder=OUT/('capture-'+row['case']);cap=json.loads((folder/'manifest.json').read_text());probe=json.loads((folder/'probes152.json').read_text());self.assertEqual(cap['scene'],old['scene']);self.assertEqual(cap['model_sha256'],row['sha256']);self.assertEqual(sha(cap['render']),cap['render_sha256']);self.assertEqual(cap['adapter_sha256'],sha(T/'render_sampling152.py'));self.assertEqual(probe['polygons'],819200);self.assertEqual(probe['normal_UV'],'UVMap.003');self.assertEqual(probe['normal_dimensions'],[1024,1024]);self.assertEqual(probe['normal_color_space'],'Non-Color');self.assertAlmostEqual(probe['normal_strength'],1.65,delta=1e-6);self.assertTrue(probe['whole_bounding_box_inside_frame'])
            with Image.open(cap['render']) as image:image.load();self.assertEqual(image.size,(800,800))


frame_test=legacy['Compound149'].test_indexed_normal_tangent_basis_both_cases;frame_test.__globals__['pair']=pair;Sampling152.test_indexed_normal_tangent_basis_both_cases=frame_test
if __name__=='__main__':
    names=['test_analytical_surface_not_only_subdivision'] if RED else [n for n in unittest.defaultTestLoader.getTestCaseNames(Sampling152) if not ('--resources' in sys.argv and 'native_pair' in n)];sys.exit(not unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(Sampling152(n) for n in names)).wasSuccessful())
