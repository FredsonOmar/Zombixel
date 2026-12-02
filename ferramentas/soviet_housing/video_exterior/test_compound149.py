"""149 independent matched-body composition, resource and native QA."""
from pathlib import Path
from functools import lru_cache
import copy,hashlib,io,json,runpy,sys,unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment149';T=Path(__file__).parent;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();RED='--baseline' in sys.argv
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:h=runpy.run_path(str(T/'test_panel96.py'))['h']
finally:sys.argv=saved
rd=runpy.run_path(str(T/'build_bulb81.py'))['read']


def attr(a,key):return np.asarray(a.accessor(a.doc['meshes'][0]['primitives'][0]['attributes'][key])[1])


@lru_cache(None)
def pair():
    c=json.loads((OUT/'claim.json').read_text());c.update(json.loads((OUT/'compound-trial149.json').read_text()))
    if RED:a=h.Audit(Path(c['source_model']));q=a.run();assert not q['errors'],q['errors'];return a,a,c,None
    m=json.loads((OUT/'sample/manifest.json').read_text());models={row['case']:h.Audit(Path(row['path'])) for row in m['samples']}
    for a in models.values():q=a.run();assert not q['errors'],q['errors']
    return models['control_lowgrain149'],models['candidate149'],c,m


class Compound149(unittest.TestCase):
    def test_candidate_adds_body_to_matched_fine_control(self):
        a,b,c,m=pair();old,new=attr(a,'POSITION'),attr(b,'POSITION');delta=new[:,2].astype(float)-old[:,2];self.assertGreater(float(delta.max()),.001);self.assertGreaterEqual(float(delta.min()),0);self.assertGreater(int(np.count_nonzero(delta)),1500);self.assertLess(float(delta.max()),.004);self.assertTrue(np.array_equal(old[:,:2],new[:,:2]));i=np.rint((old[:,:2].astype(float)-[c['tile_bounds'][0],c['tile_bounds'][2]])/.000375).astype(int)
        with np.load(OUT/'sample/compound-fields149.npz',allow_pickle=False) as f:
            self.assertTrue(np.array_equal(old,f['control'][i[:,1],i[:,0]]));self.assertTrue(np.array_equal(new,f['candidate'][i[:,1],i[:,0]]));self.assertLessEqual(float(abs(delta-f['macro'][i[:,1],i[:,0]]).max()),float(np.spacing(np.float32(4.5))))
        for key in ['TEXCOORD_0','TEXCOORD_1','TEXCOORD_2','TEXCOORD_3']:self.assertTrue(np.array_equal(attr(a,key),attr(b,key)))

    def test_independent_polygon_bodies_and_fine_composition(self):
        _,_,c,m=pair();self.assertEqual(c['grain_gain'],.45);self.assertEqual(c['heights'],[.0028,.0022,.0018]);self.assertEqual(c['boundary_seed'],149031);self.assertEqual(c['boundary_noise_sizes'],[37,89]);self.assertEqual(c['edge_width'],.010)
        with np.load(c['source_fields'],allow_pickle=False) as f:original=f['candidate'].copy();substrate=f['substrate'].copy()
        with np.load(OUT/'sample/compound-fields149.npz',allow_pickle=False) as f:observed={key:f[key].copy() for key in f.files}
        n=substrate.shape[0];rng=np.random.default_rng(149031);maps=[]
        for size in (37,89):maps.append(np.asarray(Image.fromarray(rng.random((size,size)).astype('<f4')).resize((n,n),Image.Resampling.BILINEAR),dtype=float)-.5)
        jitter=.018*(.7*maps[0]+.3*maps[1]);patches=[];weights=[]
        for vertices,height,slopes in zip(c['patch_polygons'],c['heights'],c['top_slopes']):
            distance=np.empty((n,n),float)
            for iy in range(n):
                for ix in range(n):
                    px,py=ix/(n-1),iy/(n-1);inside=False;closest=float('inf')
                    for A,B in zip(vertices,vertices[1:]+vertices[:1]):
                        dx,dy=B[0]-A[0],B[1]-A[1];u=max(0.,min(1.,((px-A[0])*dx+(py-A[1])*dy)/(dx*dx+dy*dy)));closest=min(closest,((px-A[0]-u*dx)**2+(py-A[1]-u*dy)**2)**.5)
                        if (A[1]>py)!=(B[1]>py) and px<A[0]+(py-A[1])*dx/dy:inside=not inside
                    distance[iy,ix]=closest if inside else -closest
            w=np.clip(.5+(distance+jitter)/.010,0,1);w=w*w*(3-2*w);cx=sum(p[0] for p in vertices)/len(vertices);cy=sum(p[1] for p in vertices)/len(vertices);x,y=np.meshgrid(np.arange(n)/(n-1),np.arange(n)/(n-1));patches.append(height*w*(1+slopes[0]*(x-cx)+slopes[1]*(y-cy)));weights.append(w)
        macro=np.max(patches,axis=0);self.assertLess(float(abs(macro-observed['macro']).max()),1e-14);self.assertLess(float(abs(np.array(weights)-observed['weights']).max()),1e-12);self.assertLess(float(abs(np.array(patches)-observed['patches']).max()),1e-14);base=4.5+substrate.astype(float);low=base+.45*(original[:,:,2].astype(float)-base);self.assertTrue(np.array_equal(observed['control'][:,:,2],low.astype('<f4')));self.assertTrue(np.array_equal(observed['candidate'][:,:,2],(low+macro).astype('<f4')));self.assertTrue(np.array_equal(observed['original'],original));self.assertTrue(np.array_equal(observed['substrate'],substrate));self.assertEqual(m['patch_recipe_count'],3)

    def test_document_and_BIN_preserved_outside_geometry_allowlist(self):
        a,b,c,m=pair();od,ob=rd(c['source_model']);op=od['meshes'][0]['primitives'][0]
        for model in (a,b):
            nd,nb=rd(model.path);normalized=copy.deepcopy(nd);record=normalized['asset']['extras'].pop('compound149');self.assertEqual(record['source_model_sha256'],sha(c['source_model']));self.assertEqual(record['trial_sha256'],sha(OUT/'compound-trial149.json'));self.assertEqual(record['primary_reference_sha256'],c['primary_reference_sha256']);data=bytearray(nb)
            for key in ['POSITION','NORMAL','TANGENT']:
                ai=op['attributes'][key];normalized['accessors'][ai]=od['accessors'][ai];v=od['bufferViews'][od['accessors'][ai]['bufferView']];offset=v.get('byteOffset',0)+od['accessors'][ai].get('byteOffset',0);length=v['byteLength'];data[offset:offset+length]=ob[offset:offset+length]
            self.assertEqual(normalized,od);self.assertEqual(bytes(data),ob);self.assertEqual(len(nb),len(ob));self.assertEqual(model.stats['triangles'],204800);self.assertEqual(model.stats['degenerate_triangles'],0)

    def test_indexed_normal_tangent_basis_both_cases(self):
        a,b,_,_=pair()
        for model in (a,b):
            p=model.doc['meshes'][0]['primitives'][0];ids=np.asarray(model.accessor(p['indices'])[1]).reshape(-1,3);pos=attr(model,'POSITION')[ids].astype(float);n=attr(model,'NORMAL')[ids].astype(float);t=attr(model,'TANGENT')[ids].astype(float);uv=attr(model,'TEXCOORD_0')[ids].astype(float);e1,e2=pos[:,1]-pos[:,0],pos[:,2]-pos[:,0];face=np.cross(e1,e2);self.assertTrue(np.all(face[:,2]>0));self.assertTrue(np.all(np.sum(face[:,None,:]*n,axis=2)>0));self.assertLess(float(abs(np.linalg.norm(n,axis=2)-1).max()),2e-6);self.assertLess(float(abs(np.linalg.norm(t[:,:,:3],axis=2)-1).max()),2e-6);self.assertLess(float(abs(np.sum(n*t[:,:,:3],axis=2)).max()),2e-6);d1,d2=uv[:,1]-uv[:,0],uv[:,2]-uv[:,0];det=d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0];gt=(e1*d2[:,1,None]-e2*d1[:,1,None])/det[:,None];gb=(e2*d1[:,0,None]-e1*d2[:,0,None])/det[:,None];pr=gt[:,None,:]-n*np.sum(n*gt[:,None,:],axis=2)[:,:,None];pr/=np.linalg.norm(pr,axis=2)[:,:,None];self.assertGreater(float(np.sum(pr*t[:,:,:3],axis=2).min()),.99999);self.assertTrue(np.all(np.sum(np.cross(n,t[:,:,:3])*gb[:,None,:],axis=2)*t[:,:,3]>0))

    def test_frozen_inputs_and_all_image_payloads(self):
        a,b,c,m=pair()
        for p,v in c['frozen_inputs'].items():self.assertEqual(sha(p),v,p)
        for p,v in c['protected_models'].items():self.assertEqual(sha(p),v,p)
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),c['STOP_sha256']);self.assertEqual(sha(c['primary_reference']),c['primary_reference_sha256']);self.assertEqual(sha(T/'build_compound149.py'),m['generator_sha256']);self.assertEqual(sha(T/'surface_compound149.py'),m['surface_sha256']);self.assertEqual(sha(OUT/'claim.json'),m['claim_sha256']);self.assertEqual(sha(OUT/'compound-trial149.json'),m['trial_config_sha256']);self.assertEqual(sha(m['fields']),m['fields_sha256'])
        for row in m['samples']:self.assertEqual(sha(row['path']),row['sha256'])
        for model in (a,b):
            for im in model.doc['images']:
                v=model.doc['bufferViews'][im['bufferView']];raw=model.buffers[v.get('buffer',0)][v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]
                with Image.open(io.BytesIO(raw)) as image:image.load()

    def test_native_pair_same144_scene_and_PBR(self):
        _,_,c,m=pair();prior=json.loads(Path(c['source_capture']).read_text())
        for row in m['samples']:
            folder=OUT/('capture-'+row['case']);cap=json.loads((folder/'manifest.json').read_text());p=json.loads((folder/'probes149.json').read_text());self.assertEqual(cap['scene'],prior['scene']);self.assertEqual(cap['model_sha256'],row['sha256']);self.assertEqual(sha(cap['render']),cap['render_sha256']);self.assertEqual(cap['adapter_sha256'],sha(T/'render_compound149.py'));self.assertEqual(p['polygons'],204800);self.assertEqual(p['normal_UV'],'UVMap.003');self.assertEqual(p['texture_UV'],'UVMap.003');self.assertEqual(p['normal_dimensions'],[1024,1024]);self.assertEqual(p['normal_color_space'],'Non-Color');self.assertAlmostEqual(p['normal_strength'],1.65,delta=1e-6);self.assertTrue(p['whole_bounding_box_inside_frame']);self.assertLess(p['max_imported_UV3_error'],3e-5)
            with Image.open(cap['render']) as image:image.load();self.assertEqual(image.size,(800,800))


if __name__=='__main__':
    names=['test_candidate_adds_body_to_matched_fine_control'] if RED else [n for n in unittest.defaultTestLoader.getTestCaseNames(Compound149) if not ('--resources' in sys.argv and 'native_pair' in n)];sys.exit(not unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(Compound149(n) for n in names)).wasSuccessful())
