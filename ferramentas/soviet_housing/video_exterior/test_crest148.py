"""148 independent interrupted-profile recipe/resources and native checks."""
from pathlib import Path
from functools import lru_cache
import copy,hashlib,io,json,runpy,sys,unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment148';T=Path(__file__).parent;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();RED='--baseline' in sys.argv
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:h=runpy.run_path(str(T/'test_panel96.py'))['h']
finally:sys.argv=saved
rd=runpy.run_path(str(T/'build_bulb81.py'))['read']


def attr(a,key):return np.asarray(a.accessor(a.doc['meshes'][0]['primitives'][0]['attributes'][key])[1])


@lru_cache(None)
def pair():
    c=json.loads((OUT/'claim.json').read_text());c.update(json.loads((OUT/'crest-trial148.json').read_text()));a=h.Audit(Path(c['source_model']));q=a.run();assert not q['errors'],q['errors']
    if RED:return a,a,c,None
    m=json.loads((OUT/'sample/manifest.json').read_text());b=h.Audit(Path(m['path']));q=b.run();assert not q['errors'],q['errors'];return a,b,c,m


class Crest148(unittest.TestCase):
    def test_interrupted_profile_changes_only_boundary(self):
        a,b,c,m=pair();old,new=attr(a,'POSITION'),attr(b,'POSITION');delta=new[:,2].astype(float)-old[:,2];self.assertGreater(float(delta.max()),.00005);self.assertLess(float(delta.min()),-.00005);self.assertGreater(int(np.count_nonzero(delta)),1500);self.assertLess(float(abs(delta).max()),.0005);self.assertTrue(np.array_equal(old[:,:2],new[:,:2]))
        i=np.rint((old[:,:2].astype(float)-[c['tile_bounds'][0],c['tile_bounds'][2]])/.000375).astype(int)
        with np.load(OUT/'sample/crest-fields148.npz',allow_pickle=False) as f:
            self.assertTrue(np.array_equal(old,f['narrow'][i[:,1],i[:,0]]));self.assertTrue(np.array_equal(new,f['candidate'][i[:,1],i[:,0]]));outside=~f['boundary'][i[:,1],i[:,0]];self.assertTrue(np.array_equal(new[outside],old[outside]));self.assertGreater(int(outside.sum()),300000)
        for key in ['TEXCOORD_0','TEXCOORD_1','TEXCOORD_2','TEXCOORD_3']:self.assertTrue(np.array_equal(attr(a,key),attr(b,key)))

    def test_independent_gate_and_pointwise_profile_envelope(self):
        _,_,c,m=pair();self.assertEqual(c['seed'],148031);self.assertEqual(c['gate_sizes'],[18,43]);self.assertEqual(c['gate_weights'],[.75,.25]);self.assertEqual(c['gate_thresholds'],[.44,.56])
        with np.load(c['source_fields'],allow_pickle=False) as f:wide=f['source'].copy();narrow=f['candidate'].copy()
        with np.load(OUT/'sample/crest-fields148.npz',allow_pickle=False) as f:observed={key:f[key].copy() for key in f.files}
        n=narrow.shape[0];rng=np.random.default_rng(148031);maps=[]
        for size in (18,43):maps.append(np.asarray(Image.fromarray(rng.random((size,size)).astype('<f4')).resize((n,n),Image.Resampling.BILINEAR),dtype=float))
        field=.75*maps[0]+.25*maps[1];gate=np.empty_like(field)
        for iy in range(n):
            for ix in range(n):
                value=float(field[iy,ix]);t=max(0.,min(1.,(value-.44)/(.56-.44)));gate[iy,ix]=3*t**2-2*t**3
        self.assertLess(float(abs(field-observed['gate_field']).max()),1e-15);self.assertLess(float(abs(gate-observed['gate']).max()),1e-14);gate=observed['gate'];boundary=wide[:,:,2]!=narrow[:,:,2];self.assertTrue(np.array_equal(boundary,observed['boundary']));self.assertGreater(np.count_nonzero(boundary&(gate==0)),50);self.assertGreater(np.count_nonzero(boundary&(gate==1)),50);self.assertGreater(np.count_nonzero(boundary&(gate>0)&(gate<1)),50)
        expected=narrow.copy();expected[:,:,2]=(wide[:,:,2].astype(float)+gate*(narrow[:,:,2].astype(float)-wide[:,:,2].astype(float))).astype('<f4');self.assertTrue(np.array_equal(expected,observed['candidate']));self.assertTrue(np.array_equal(observed['wide'],wide));self.assertTrue(np.array_equal(observed['narrow'],narrow));self.assertTrue(np.all(expected[:,:,2]>=np.minimum(wide[:,:,2],narrow[:,:,2])));self.assertTrue(np.all(expected[:,:,2]<=np.maximum(wide[:,:,2],narrow[:,:,2])));self.assertEqual(float(expected[:,:,2].max()),float(narrow[:,:,2].max()));self.assertTrue(np.array_equal(expected[gate==0],wide[gate==0]));self.assertTrue(np.array_equal(expected[gate==1],narrow[gate==1]))

    def test_complete_document_BIN_and_unchanged_resources(self):
        a,b,c,m=pair();od,ob=rd(c['source_model']);nd,nb=rd(m['path']);normalized=copy.deepcopy(nd);record=normalized['asset']['extras'].pop('crest148');self.assertEqual(record['source_model_sha256'],sha(c['source_model']));self.assertEqual(record['trial_sha256'],sha(OUT/'crest-trial148.json'));data=bytearray(nb);op=od['meshes'][0]['primitives'][0]
        for key in ['POSITION','NORMAL','TANGENT']:
            ai=op['attributes'][key];normalized['accessors'][ai]=od['accessors'][ai];v=od['bufferViews'][od['accessors'][ai]['bufferView']];offset=v.get('byteOffset',0)+od['accessors'][ai].get('byteOffset',0);length=v['byteLength'];data[offset:offset+length]=ob[offset:offset+length]
        self.assertEqual(normalized,od);self.assertEqual(bytes(data),ob);self.assertEqual(len(nb),len(ob));self.assertEqual(b.stats['triangles'],204800);self.assertEqual(b.stats['degenerate_triangles'],0)

    def test_indexed_normal_tangent_basis(self):
        _,model,_,_=pair();p=model.doc['meshes'][0]['primitives'][0];ids=np.asarray(model.accessor(p['indices'])[1]).reshape(-1,3);pos=attr(model,'POSITION')[ids].astype(float);n=attr(model,'NORMAL')[ids].astype(float);t=attr(model,'TANGENT')[ids].astype(float);uv=attr(model,'TEXCOORD_0')[ids].astype(float);e1,e2=pos[:,1]-pos[:,0],pos[:,2]-pos[:,0];face=np.cross(e1,e2);self.assertTrue(np.all(face[:,2]>0));self.assertTrue(np.all(np.sum(face[:,None,:]*n,axis=2)>0));self.assertLess(float(abs(np.linalg.norm(n,axis=2)-1).max()),2e-6);self.assertLess(float(abs(np.linalg.norm(t[:,:,:3],axis=2)-1).max()),2e-6);self.assertLess(float(abs(np.sum(n*t[:,:,:3],axis=2)).max()),2e-6);d1,d2=uv[:,1]-uv[:,0],uv[:,2]-uv[:,0];det=d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0];gt=(e1*d2[:,1,None]-e2*d1[:,1,None])/det[:,None];gb=(e2*d1[:,0,None]-e1*d2[:,0,None])/det[:,None];pr=gt[:,None,:]-n*np.sum(n*gt[:,None,:],axis=2)[:,:,None];pr/=np.linalg.norm(pr,axis=2)[:,:,None];self.assertGreater(float(np.sum(pr*t[:,:,:3],axis=2).min()),.99999);self.assertTrue(np.all(np.sum(np.cross(n,t[:,:,:3])*gb[:,None,:],axis=2)*t[:,:,3]>0))

    def test_frozen_inputs_and_decoded_images(self):
        _,b,c,m=pair()
        for p,v in c['frozen_inputs'].items():self.assertEqual(sha(p),v,p)
        for p,v in c['protected_models'].items():self.assertEqual(sha(p),v,p)
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),c['STOP_sha256']);self.assertEqual(sha(T/'build_crest148.py'),m['generator_sha256']);self.assertEqual(sha(T/'surface_crest148.py'),m['surface_sha256']);self.assertEqual(sha(OUT/'claim.json'),m['claim_sha256']);self.assertEqual(sha(OUT/'crest-trial148.json'),m['trial_config_sha256']);self.assertEqual(sha(m['path']),m['sha256']);self.assertEqual(sha(m['fields']),m['fields_sha256'])
        for im in b.doc['images']:
            v=b.doc['bufferViews'][im['bufferView']];raw=b.buffers[v.get('buffer',0)][v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]
            with Image.open(io.BytesIO(raw)) as image:image.load()

    def test_native_exact_scene_and_material(self):
        _,_,c,m=pair();prior=json.loads(Path(c['source_capture']).read_text());folder=OUT/'capture-after';cap=json.loads((folder/'manifest.json').read_text());p=json.loads((folder/'probes148.json').read_text());self.assertEqual(cap['scene'],prior['scene']);self.assertEqual(cap['model_sha256'],m['sha256']);self.assertEqual(sha(cap['render']),cap['render_sha256']);self.assertEqual(cap['adapter_sha256'],sha(T/'render_crest148.py'));self.assertEqual(p['polygons'],204800);self.assertEqual(p['normal_UV'],'UVMap.003');self.assertEqual(p['texture_UV'],'UVMap.003');self.assertEqual(p['normal_dimensions'],[1024,1024]);self.assertEqual(p['normal_color_space'],'Non-Color');self.assertAlmostEqual(p['normal_strength'],1.65,delta=1e-6);self.assertTrue(p['whole_bounding_box_inside_frame']);self.assertLess(p['max_imported_UV3_error'],3e-5)
        with Image.open(cap['render']) as image:image.load();self.assertEqual(image.size,(800,800))


if __name__=='__main__':
    names=['test_interrupted_profile_changes_only_boundary'] if RED else [n for n in unittest.defaultTestLoader.getTestCaseNames(Crest148) if not ('--resources' in sys.argv and 'native_exact' in n)];sys.exit(not unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(Crest148(n) for n in names)).wasSuccessful())
