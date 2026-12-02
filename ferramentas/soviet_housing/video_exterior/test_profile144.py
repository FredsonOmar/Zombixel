"""144 shape-profile QA, not physical roundness or appearance approval."""
from pathlib import Path
from functools import lru_cache
import copy,hashlib,io,json,runpy,sys,unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment144';T=Path(__file__).parent;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();RED='--baseline' in sys.argv
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:h=runpy.run_path(str(T/'test_panel96.py'))['h']
finally:sys.argv=saved
rd=runpy.run_path(str(T/'build_bulb81.py'))['read']


def attr(a,key):return np.asarray(a.accessor(a.doc['meshes'][0]['primitives'][0]['attributes'][key])[1])


@lru_cache(None)
def pair():
    c=json.loads((OUT/'claim.json').read_text());c.update(json.loads((OUT/'profile-trial144.json').read_text()));a=h.Audit(Path(c['source_model']));q=a.run();assert not q['errors'],q['errors'];b=a if RED else h.Audit(OUT/'sample/candidate144.glb')
    if not RED:q=b.run();assert not q['errors'],q['errors']
    return a,b,c


class Profile144(unittest.TestCase):
    def test_profile_changes_shape_only_in_both_Z_directions(self):
        a,b,c=pair();old,new=attr(a,'POSITION'),attr(b,'POSITION');delta=new[:,2].astype(float)-old[:,2];self.assertGreater(float(delta.max()),c['min_positive_delta']);self.assertLess(float(delta.min()),-c['min_negative_delta']);self.assertLess(float(abs(delta).max()),c['max_deltaZ']);self.assertGreater(int(np.count_nonzero(delta)),1500);self.assertTrue(np.array_equal(old[:,:2],new[:,:2]));lo,hi,bo,to=c['tile_bounds'];ij=np.rint((old[:,:2].astype(float)-[lo,bo])/.000375).astype(int)
        with np.load(OUT/'sample/profile-fields144.npz',allow_pickle=False) as f:self.assertTrue(np.array_equal(old,f['original'][ij[:,1],ij[:,0]]));self.assertTrue(np.array_equal(new,f['candidate'][ij[:,1],ij[:,0]]));substrate=f['substrate']
        with np.load(c['source_fields'],allow_pickle=False) as f:self.assertTrue(np.array_equal(substrate,f['substrate']))
        for key in ['TEXCOORD_0','TEXCOORD_1','TEXCOORD_2','TEXCOORD_3']:self.assertTrue(np.array_equal(attr(a,key),attr(b,key)))
        manifest=json.loads((OUT/'sample/manifest.json').read_text());self.assertEqual(manifest['grain_record_count'],5866);self.assertEqual(sha(c['source_grain_records']),manifest['grain_records_sha256'])

    def test_independent_rounded_profile_recipe_on_exported_grid(self):
        _,_,c=pair()
        with np.load(OUT/'sample/profile-fields144.npz',allow_pickle=False) as f:grid=f['original'];candidate=f['candidate']
        n=grid.shape[0];rng=np.random.default_rng(144033);ids=np.unique(np.r_[rng.choice(n*n,1200,replace=False),np.arange(0,n,16),np.arange(0,n,16)+(n-1)*n,np.arange(0,n,16)*n,np.arange(0,n,16)*n+n-1]);xy=grid[:,:,:2].reshape(-1,2)[ids].astype(float);grain=np.zeros(len(ids))
        for row in json.loads(Path(c['source_grain_records']).read_text()):
            x,y=xy[:,0]-row['center'][0],xy[:,1]-row['center'][1];co,si=np.cos(row['angle']),np.sin(row['angle']);u=(x*co+y*si)/row['radii'][0];v=(-x*si+y*co)/row['radii'][1];planes=np.array([(u*np.cos(ph)+v*np.sin(ph))/den for ph,den in zip(row['phases'],row['denominators'])]);maximum=planes.max(axis=0);rho=maximum+np.log(np.exp(c['support_rounding_k']*(planes-maximum)).mean(axis=0))/c['support_rounding_k'];a,b,cc,d=row['tilt'];A=.74+a*u+b*v;B=.80+cc*u+d*v;k=c['cap_soft_k'];cap=np.minimum(A,B)-np.log1p(np.exp(-k*abs(A-B)))/k+np.log1p(np.exp(-k*.06))/k-c['cap_curvature']*(u*u+v*v);ramp=np.clip((1-rho)/c['shoulder_width'],0,1);ramp=ramp*ramp*(3-2*ramp);grain=np.maximum(grain,row['height']*np.maximum(cap,0)*ramp)
        base,_=runpy.run_path(str(T/'surface_local132.py'))['recipe']();gx=np.clip((xy[:,0]-8.18)/.0015,0,400);gy=np.clip((xy[:,1]-4.38)/.0015,0,400);ix=np.minimum(gx.astype(int),399);iy=np.minimum(gy.astype(int),399);u,v=gx-ix,gy-iy;sub=base[iy,ix]*(1-u)*(1-v)+base[iy,ix+1]*u*(1-v)+base[iy+1,ix]*(1-u)*v+base[iy+1,ix+1]*u*v;expected=(4.5+(sub+np.logaddexp(0,(grain-sub)/.00013)*.00013)).astype('<f4');self.assertTrue(np.array_equal(expected,candidate[:,:,2].ravel()[ids]))

    def test_exact_doc_and_BIN_except_declared_PNT_ranges(self):
        a,b,c=pair();old,ob=rd(c['source_model']);new,nb=rd(OUT/'sample/candidate144.glb');normalized=copy.deepcopy(new);extras=normalized['asset']['extras'];record=extras.pop('profile144');self.assertEqual(record['source_model_sha256'],sha(c['source_model']));self.assertEqual(record['trial_sha256'],sha(OUT/'profile-trial144.json'))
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
        m=json.loads((OUT/'sample/manifest.json').read_text());self.assertEqual(sha(m['path']),m['sha256']);self.assertEqual(sha(T/'build_profile144.py'),m['generator_sha256']);self.assertEqual(sha(T/'surface_profile144.py'),m['surface_sha256']);self.assertEqual(sha(OUT/'profile-trial144.json'),m['trial_config_sha256'])
        for im in b.doc['images']:
            view=b.doc['bufferViews'][im['bufferView']];raw=b.buffers[view.get('buffer',0)][view.get('byteOffset',0):view.get('byteOffset',0)+view['byteLength']]
            with Image.open(io.BytesIO(raw)) as image:image.load()

    def test_native_same_camera_light_UV_and_finish(self):
        _,_,c=pair();old=json.loads(Path(c['source_delivery']).read_text())['capture'];new=json.loads((OUT/'capture-after/manifest.json').read_text());probe=json.loads((OUT/'capture-after/probes144.json').read_text());self.assertEqual(new['scene'],old['scene']);self.assertEqual(sha(new['model']),new['model_sha256']);self.assertEqual(sha(new['render']),new['render_sha256']);self.assertEqual(new['adapter_sha256'],sha(T/'render_profile144.py'));self.assertEqual(probe['polygons'],204800);self.assertEqual(probe['normal_UV'],'UVMap.003');self.assertEqual(probe['texture_UV'],'UVMap.003');self.assertEqual(probe['normal_dimensions'],[1024,1024]);self.assertEqual(probe['normal_color_space'],'Non-Color');self.assertAlmostEqual(probe['normal_strength'],1.65,delta=1e-6);self.assertTrue(probe['whole_bounding_box_inside_frame']);self.assertLess(probe['max_imported_UV3_error'],3e-5)
        with Image.open(new['render']) as im:im.load();self.assertEqual(im.size,(800,800))


if __name__=='__main__':
    names=['test_profile_changes_shape_only_in_both_Z_directions'] if RED else [n for n in unittest.defaultTestLoader.getTestCaseNames(Profile144) if not ('--resources' in sys.argv and 'native_same' in n)];sys.exit(not unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(Profile144(n) for n in names)).wasSuccessful())
