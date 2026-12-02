"""150: recipe similarity, independent sampled profiles and full resource checks."""
from pathlib import Path
from functools import lru_cache
import copy,hashlib,io,json,math,runpy,sys,unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment150';T=Path(__file__).parent;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();RED='--baseline' in sys.argv
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:legacy=runpy.run_path(str(T/'test_compound149.py'));h=legacy['h']
finally:sys.argv=saved
rd=runpy.run_path(str(T/'build_bulb81.py'))['read']


def attr(a,key):return np.asarray(a.accessor(a.doc['meshes'][0]['primitives'][0]['attributes'][key])[1])


@lru_cache(None)
def pair():
    c=json.loads((OUT/'claim.json').read_text());c.update(json.loads((OUT/'scale-trial150.json').read_text()));a=h.Audit(Path(c['source_model']));q=a.run();assert not q['errors'],q['errors']
    if RED:return a,a,c,None
    m=json.loads((OUT/'sample/manifest.json').read_text());b=h.Audit(Path(m['path']));q=b.run();assert not q['errors'],q['errors'];return a,b,c,m


class Scale150(unittest.TestCase):
    def test_actual_geometry_changes_with_frozen_macro(self):
        a,b,c,m=pair();old,new=attr(a,'POSITION'),attr(b,'POSITION');delta=new[:,2].astype(float)-old[:,2];self.assertGreater(float(abs(delta).max()),.0003);self.assertGreater(int(np.count_nonzero(delta)),1500);self.assertLess(float(abs(delta).max()),.004);self.assertTrue(np.array_equal(old[:,:2],new[:,:2]));i=np.rint((old[:,:2].astype(float)-[c['tile_bounds'][0],c['tile_bounds'][2]])/.000375).astype(int)
        with np.load(OUT/'sample/scale-fields150.npz',allow_pickle=False) as f:
            self.assertTrue(np.array_equal(old,f['source'][i[:,1],i[:,0]]));self.assertTrue(np.array_equal(new,f['candidate'][i[:,1],i[:,0]]))
        for key in ['TEXCOORD_0','TEXCOORD_1','TEXCOORD_2','TEXCOORD_3']:self.assertTrue(np.array_equal(attr(a,key),attr(b,key)))

    def test_recipe_similarity_nominal_area_and_seed(self):
        _,_,c,m=pair();parents=json.loads(Path(c['source_records']).read_text());children=json.loads(Path(m['records']).read_text());self.assertEqual(len(children),len(parents)*2);self.assertEqual(c['radius_scale'],math.sqrt(.5));self.assertEqual(c['height_scale'],math.sqrt(.5));self.assertEqual(c['grain_gain'],.45);self.assertEqual(c['children_per_parent'],2);self.assertEqual(c['center_jitter_fraction'],.52);rng=np.random.default_rng(150031)
        for index,p in enumerate(parents):
            nominal_area=0.
            for child in range(2):
                row=children[index*2+child];rho=math.sqrt(float(rng.random()));theta=float(rng.uniform(0,2*math.pi));dx=.52*p['radii'][0]*rho*math.cos(theta);dy=.52*p['radii'][1]*rho*math.sin(theta);angle=p['angle'];center=[p['center'][0]+math.cos(angle)*dx-math.sin(angle)*dy,p['center'][1]+math.sin(angle)*dx+math.cos(angle)*dy];self.assertLess(max(abs(row['center'][k]-center[k]) for k in (0,1)),1e-12);self.assertEqual(row['parent150'],index);self.assertEqual(row['child150'],child)
                for k in (0,1):self.assertEqual(row['radii'][k],p['radii'][k]*math.sqrt(.5))
                self.assertEqual(row['height'],p['height']*math.sqrt(.5));reduced=copy.deepcopy(row)
                for key in ['center','radii','height','parent150','child150']:reduced.pop(key)
                expected=copy.deepcopy(p)
                for key in ['center','radii','height']:expected.pop(key)
                self.assertEqual(reduced,expected);nominal_area+=row['radii'][0]*row['radii'][1]
            self.assertAlmostEqual(nominal_area/(p['radii'][0]*p['radii'][1]),1.,delta=5e-16)

    def test_independent_profile_witnesses_and_macro_exact(self):
        _,_,c,m=pair();rows=json.loads(Path(m['records']).read_text());profile=json.loads(Path(c['profile_config']).read_text())
        with np.load(c['source_fields'],allow_pickle=False) as f:source={k:f[k].copy() for k in ('macro','substrate','candidate')}
        with np.load(m['fields'],allow_pickle=False) as f:actual={k:f[k].copy() for k in f.files}
        self.assertTrue(np.array_equal(source['macro'],actual['macro']));self.assertTrue(np.array_equal(source['substrate'],actual['substrate']));self.assertTrue(np.array_equal(source['candidate'],actual['source']));self.assertTrue(np.array_equal(actual['candidate'][:,:,:2],actual['source'][:,:,:2]));xy=actual['candidate'][:,:,:2].astype(float);centers=np.array([row['center'] for row in rows]);radii=np.array([row['radii'] for row in rows]);extents=radii.max(axis=1)*2+.000002;n=xy.shape[0]
        for iy,ix in [(0,0),(n-1,n-1),(160,160),*[(int(a),int(bb)) for a,bb in np.random.default_rng(150032).integers(0,n,(157,2))]]:
            x,y=xy[iy,ix];ids=np.flatnonzero(np.all(abs(centers-[x,y])<=extents[:,None],axis=1));grain=0.
            for ri in ids:
                row=rows[ri];dx=x-row['center'][0];dy=y-row['center'][1];co,si=math.cos(row['angle']),math.sin(row['angle']);u=(dx*co+dy*si)/row['radii'][0];v=(-dx*si+dy*co)/row['radii'][1];planes=[(u*math.cos(a)+v*math.sin(a))/den for a,den in zip(row['phases'],row['denominators'])];k=profile['support_rounding_k'];peak=max(planes);distance=peak+math.log(sum(math.exp((z-peak)*k) for z in planes))/k-math.log(len(planes))/k;a,bb,cc,d=row['tilt'];A=.74+a*u+bb*v;B=.80+cc*u+d*v;k=profile['cap_soft_k'];floor=min(A,B);softmin=floor-math.log(math.exp(-k*(A-floor))+math.exp(-k*(B-floor)))/k;center=math.log1p(math.exp(-k*(.80-.74)))/k;cap=max(0.,softmin+center-profile['cap_curvature']*(u*u+v*v));t=max(0.,min(1.,(1-distance)/profile['shoulder_width']));grain=max(grain,row['height']*cap*t*t*(3-2*t))
            self.assertLess(abs(float(actual['grain'][iy,ix])-float(np.float32(grain))),2e-9);substrate=float(actual['substrate'][iy,ix]);height=np.float32(4.5+substrate+float(np.logaddexp(0.,(grain-substrate)/.00013))*.00013);self.assertEqual(actual['height'][iy,ix],height)
        base=4.5+actual['substrate'].astype(float);expected=(base+.45*(actual['height'].astype(float)-base)+actual['macro']).astype('<f4');self.assertTrue(np.array_equal(expected,actual['candidate'][:,:,2]))

    def test_document_BIN_preservation_and_images(self):
        a,b,c,m=pair();od,ob=rd(c['source_model']);nd,nb=rd(m['path']);normalized=copy.deepcopy(nd);record=normalized['asset']['extras'].pop('scale150');self.assertEqual(record['source_model_sha256'],sha(c['source_model']));self.assertEqual(record['trial_sha256'],sha(OUT/'scale-trial150.json'));op=od['meshes'][0]['primitives'][0];data=bytearray(nb)
        for key in ['POSITION','NORMAL','TANGENT']:
            ai=op['attributes'][key];normalized['accessors'][ai]=od['accessors'][ai];v=od['bufferViews'][od['accessors'][ai]['bufferView']];offset=v.get('byteOffset',0)+od['accessors'][ai].get('byteOffset',0);length=v['byteLength'];data[offset:offset+length]=ob[offset:offset+length]
        self.assertEqual(normalized,od);self.assertEqual(bytes(data),ob);self.assertEqual(b.stats['triangles'],204800);self.assertEqual(b.stats['degenerate_triangles'],0)
        for im in b.doc['images']:
            v=b.doc['bufferViews'][im['bufferView']];raw=b.buffers[v.get('buffer',0)][v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]
            with Image.open(io.BytesIO(raw)) as image:image.load()

    def test_frozen_inputs_model_and_recipe_hashes(self):
        _,_,c,m=pair()
        for p,v in c['frozen_inputs'].items():self.assertEqual(sha(p),v,p)
        for p,v in c['protected_models'].items():self.assertEqual(sha(p),v,p)
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),c['STOP_sha256']);self.assertEqual(sha(c['primary_reference']),c['primary_reference_sha256'])
        for key,path in [('generator_sha256',T/'build_scale150.py'),('surface_sha256',T/'surface_scale150.py'),('claim_sha256',OUT/'claim.json'),('trial_config_sha256',OUT/'scale-trial150.json'),('fields_sha256',Path(m['fields'])),('records_sha256',Path(m['records'])),('sha256',Path(m['path']))]:self.assertEqual(sha(path),m[key])

    def test_native_same149_scene_and_PBR(self):
        _,_,c,m=pair();prior=json.loads(Path(c['source_capture']).read_text());folder=OUT/'capture-after';cap=json.loads((folder/'manifest.json').read_text());p=json.loads((folder/'probes150.json').read_text());self.assertEqual(cap['scene'],prior['scene']);self.assertEqual(cap['model_sha256'],m['sha256']);self.assertEqual(sha(cap['render']),cap['render_sha256']);self.assertEqual(cap['adapter_sha256'],sha(T/'render_scale150.py'));self.assertEqual(p['polygons'],204800);self.assertEqual(p['normal_UV'],'UVMap.003');self.assertEqual(p['normal_dimensions'],[1024,1024]);self.assertEqual(p['normal_color_space'],'Non-Color');self.assertAlmostEqual(p['normal_strength'],1.65,delta=1e-6);self.assertTrue(p['whole_bounding_box_inside_frame'])
        with Image.open(cap['render']) as im:im.load();self.assertEqual(im.size,(800,800))


# Bind the reused indexed-frame observer to CURRENT model files, not149 globals.
frame_test=legacy['Compound149'].test_indexed_normal_tangent_basis_both_cases;frame_test.__globals__['pair']=pair
Scale150.test_indexed_frames_both_source_and_candidate=frame_test
if __name__=='__main__':
    names=['test_actual_geometry_changes_with_frozen_macro'] if RED else [n for n in unittest.defaultTestLoader.getTestCaseNames(Scale150) if not ('--resources' in sys.argv and 'native_same' in n)];sys.exit(not unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(Scale150(n) for n in names)).wasSuccessful())
