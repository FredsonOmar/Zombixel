"""143 offline recipe/preservation/native checks, not appearance approval."""
from pathlib import Path
from functools import lru_cache
import copy,hashlib,io,json,runpy,sys,unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment143';T=Path(__file__).parent;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();RED='--baseline' in sys.argv
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:h=runpy.run_path(str(T/'test_panel96.py'))['h']
finally:sys.argv=saved
rd=runpy.run_path(str(T/'build_bulb81.py'))['read']


def attr(a,key):return np.asarray(a.accessor(a.doc['meshes'][0]['primitives'][0]['attributes'][key])[1])


@lru_cache(None)
def pair():
    c=json.loads((OUT/'claim.json').read_text());c.update(json.loads((OUT/'cohesion-trial143.json').read_text()));a=h.Audit(Path(c['source_model']));q=a.run();assert not q['errors'],q['errors'];b=a if RED else h.Audit(OUT/'sample/candidate143.glb')
    if not RED:q=b.run();assert not q['errors'],q['errors']
    return a,b,c


class Cohesion143(unittest.TestCase):
    def test_nonnegative_fill_preserves_caps_peak_and_XY(self):
        a,b,c=pair();old,new=attr(a,'POSITION'),attr(b,'POSITION');delta=new[:,2].astype(float)-old[:,2];self.assertGreater(float(delta.max()),c['min_positive_delta']);self.assertGreaterEqual(float(delta.min()),0);self.assertLess(float(delta.max()),c['max_deltaZ']);self.assertGreater(int(np.count_nonzero(delta)),c['min_changed_corners']);self.assertEqual(float(old[:,2].max()),float(new[:,2].max()));self.assertTrue(np.array_equal(old[:,:2],new[:,:2]));lo,hi,bo,to=c['tile_bounds'];ij=np.rint((old[:,:2].astype(float)-[lo,bo])/.000375).astype(int)
        with np.load(OUT/'sample/cohesion-fields143.npz',allow_pickle=False) as f:
            protected=f['protected'];self.assertGreater(int(protected.sum()),1000);self.assertTrue(np.array_equal(old[protected[ij[:,1],ij[:,0]]],new[protected[ij[:,1],ij[:,0]]]));self.assertTrue(np.array_equal(old,f['original'][ij[:,1],ij[:,0]]));self.assertTrue(np.array_equal(new,f['candidate'][ij[:,1],ij[:,0]]))
        for k in ['TEXCOORD_0','TEXCOORD_1','TEXCOORD_2','TEXCOORD_3']:self.assertTrue(np.array_equal(attr(a,k),attr(b,k)))

    def test_independent_cap_weight_and_finite_stencil_oracle(self):
        _,_,c=pair()
        with np.load(c['source_fields'],allow_pickle=False) as f:grid=f['candidate'];substrate=f['substrate']
        with np.load(OUT/'sample/cohesion-fields143.npz',allow_pickle=False) as f:protected=f['protected'];weight=f['weight'];closed_actual=f['closed'];candidate=f['candidate']
        rng=np.random.default_rng(143033);n=grid.shape[0];samples=np.unique(np.r_[rng.choice(n*n,1200,replace=False),np.arange(0,n,16),np.arange(0,n,16)+(n-1)*n,np.arange(0,n,16)*n,np.arange(0,n,16)*n+n-1]);yy,xx=np.divmod(samples,n);xy=grid[:,:,:2].reshape(-1,2)[samples].astype(float);best=np.zeros(len(samples));winner=np.full(len(samples),np.inf)
        for row in json.loads(Path(c['source_grain_records']).read_text()):
            x=xy[:,0]-row['center'][0];y=xy[:,1]-row['center'][1];co,si=np.cos(row['angle']),np.sin(row['angle']);u=(x*co+y*si)/row['radii'][0];v=(-x*si+y*co)/row['radii'][1];d=np.max(np.array([(u*np.cos(ph)+v*np.sin(ph))/den for ph,den in zip(row['phases'],row['denominators'])]),axis=0);aa,bb,cc,dd=row['tilt'];value=row['height']*np.maximum(np.minimum(.74+aa*u+bb*v,.80+cc*u+dd*v),0)*np.clip((1-d)*5,0,1);wins=value>best;winner[wins]=d[wins];best=np.maximum(best,value)
        ss=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1));expected_protected=(winner<=c['cap_core_distance'])&(best-substrate.ravel()[samples]>=c['cap_exposure_width']);expected_weight=1-(1-ss((winner-c['cap_core_distance'])/c['cap_ramp_distance']))*ss((best-substrate.ravel()[samples])/c['cap_exposure_width']);expected_weight[expected_protected]=0;self.assertTrue(np.array_equal(expected_protected,protected.ravel()[samples]));self.assertLess(float(abs(expected_weight-weight.ravel()[samples]).max()),1e-6)
        H=grid[:,:,2].astype(float);radius=c['radius_cells'];offsets=[(y,x) for y in range(-radius,radius+1) for x in range(-radius,radius+1) if y*y+x*x<=radius*radius];closed=np.full(len(samples),np.inf)
        for dy,dx in offsets:
            y1=np.clip(yy+dy,0,n-1);x1=np.clip(xx+dx,0,n-1);dilation=np.full(len(samples),-np.inf)
            for sy,sx in offsets:dilation=np.maximum(dilation,H[np.clip(y1+sy,0,n-1),np.clip(x1+sx,0,n-1)])
            closed=np.minimum(closed,dilation)
        self.assertTrue(np.array_equal(closed,closed_actual.ravel()[samples]));expected=(H.ravel()[samples]+(closed-H.ravel()[samples])*c['fill_gain']*expected_weight).astype('<f4');self.assertTrue(np.array_equal(expected,candidate[:,:,2].ravel()[samples]))

    def test_exact_doc_and_BIN_except_declared_PNT_ranges(self):
        a,b,c=pair();old,ob=rd(c['source_model']);new,nb=rd(OUT/'sample/candidate143.glb');normalized=copy.deepcopy(new);extras=normalized['asset']['extras'];record=extras.pop('cohesion143');self.assertEqual(record['source_model_sha256'],sha(c['source_model']));self.assertEqual(record['trial_sha256'],sha(OUT/'cohesion-trial143.json'))
        if not extras:normalized['asset'].pop('extras')
        out=bytearray(nb);p=old['meshes'][0]['primitives'][0]
        for key in ['POSITION','NORMAL','TANGENT']:
            ai=p['attributes'][key];normalized['accessors'][ai]=old['accessors'][ai];acc=old['accessors'][ai];view=old['bufferViews'][acc['bufferView']];offset=view.get('byteOffset',0)+acc.get('byteOffset',0);length=view['byteLength'];out[offset:offset+length]=ob[offset:offset+length]
        self.assertEqual(normalized,old);self.assertEqual(bytes(out),ob);self.assertEqual(len(nb),len(ob));self.assertEqual(a.stats['triangles'],204800);self.assertEqual(b.stats['triangles'],204800);self.assertEqual(b.stats['degenerate_triangles'],0)

    def test_indexed_frames(self):
        _,b,_=pair();p=b.doc['meshes'][0]['primitives'][0];ids=np.asarray(b.accessor(p['indices'])[1]).reshape(-1,3);pos=attr(b,'POSITION')[ids].astype(float);n=attr(b,'NORMAL')[ids].astype(float);t=attr(b,'TANGENT')[ids].astype(float);uv=attr(b,'TEXCOORD_0')[ids].astype(float);e1,e2=pos[:,1]-pos[:,0],pos[:,2]-pos[:,0];face=np.cross(e1,e2);self.assertTrue(np.all(face[:,2]>0));self.assertTrue(np.all(np.sum(face[:,None,:]*n,axis=2)>0));self.assertLess(float(abs(np.linalg.norm(n,axis=2)-1).max()),2e-6);self.assertLess(float(abs(np.linalg.norm(t[:,:,:3],axis=2)-1).max()),2e-6);self.assertLess(float(abs(np.sum(n*t[:,:,:3],axis=2)).max()),2e-6);d1,d2=uv[:,1]-uv[:,0],uv[:,2]-uv[:,0];det=d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0];gt=(e1*d2[:,1,None]-e2*d1[:,1,None])/det[:,None];gb=(e2*d1[:,0,None]-e1*d2[:,0,None])/det[:,None];proj=gt[:,None,:]-n*np.sum(n*gt[:,None,:],axis=2)[:,:,None];proj/=np.linalg.norm(proj,axis=2)[:,:,None];self.assertGreater(float(np.sum(proj*t[:,:,:3],axis=2).min()),.99999);self.assertTrue(np.all(np.sum(np.cross(n,t[:,:,:3])*gb[:,None,:],axis=2)*t[:,:,3]>0))

    def test_frozen_sources_decoded_images_and_model(self):
        _,b,c=pair()
        for p,v in {**c['frozen_inputs'],**c['sources']}.items():self.assertEqual(sha(p),v,p)
        m=json.loads((OUT/'sample/manifest.json').read_text());self.assertEqual(sha(m['path']),m['sha256']);self.assertEqual(sha(T/'build_cohesion143.py'),m['generator_sha256']);self.assertEqual(sha(T/'surface_cohesion143.py'),m['surface_sha256']);self.assertEqual(sha(OUT/'cohesion-trial143.json'),m['trial_config_sha256'])
        for im in b.doc['images']:
            view=b.doc['bufferViews'][im['bufferView']];raw=b.buffers[view.get('buffer',0)][view.get('byteOffset',0):view.get('byteOffset',0)+view['byteLength']]
            with Image.open(io.BytesIO(raw)) as image:image.load()

    def test_native_same_camera_light_UV_and_finish(self):
        _,_,c=pair();old=json.loads(Path(c['source_delivery']).read_text())['capture'];new=json.loads((OUT/'capture-after/manifest.json').read_text());probe=json.loads((OUT/'capture-after/probes143.json').read_text());self.assertEqual(new['scene'],old['scene']);self.assertEqual(sha(new['model']),new['model_sha256']);self.assertEqual(sha(new['render']),new['render_sha256']);self.assertEqual(new['adapter_sha256'],sha(T/'render_cohesion143.py'));self.assertEqual(probe['polygons'],204800);self.assertEqual(probe['normal_UV'],'UVMap.003');self.assertEqual(probe['texture_UV'],'UVMap.003');self.assertEqual(probe['normal_dimensions'],[1024,1024]);self.assertEqual(probe['normal_color_space'],'Non-Color');self.assertAlmostEqual(probe['normal_strength'],1.65,delta=1e-6);self.assertTrue(probe['whole_bounding_box_inside_frame']);self.assertLess(probe['max_imported_UV3_error'],3e-5)
        with Image.open(new['render']) as im:im.load();self.assertEqual(im.size,(800,800))


if __name__=='__main__':
    names=['test_nonnegative_fill_preserves_caps_peak_and_XY'] if RED else [n for n in unittest.defaultTestLoader.getTestCaseNames(Cohesion143) if not ('--resources' in sys.argv and 'native_same' in n)];sys.exit(not unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(Cohesion143(n) for n in names)).wasSuccessful())
