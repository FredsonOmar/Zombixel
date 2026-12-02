"""146 independent polygon/stencil and paired resource/native QA."""
from pathlib import Path
from functools import lru_cache
import copy,hashlib,io,json,runpy,sys,unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment146';T=Path(__file__).parent;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();RED='--baseline' in sys.argv
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:h=runpy.run_path(str(T/'test_panel96.py'))['h']
finally:sys.argv=saved
rd=runpy.run_path(str(T/'build_bulb81.py'))['read'];values=runpy.run_path(str(T/'build_patch127.py'))['values']


def attr(a,key):return np.asarray(a.accessor(a.doc['meshes'][0]['primitives'][0]['attributes'][key])[1])


@lru_cache(None)
def pair():
    c=json.loads((OUT/'claim.json').read_text());c.update(json.loads((OUT/'connected-trial146.json').read_text()))
    if RED:a=h.Audit(Path(c['source_model']));q=a.run();assert not q['errors'],q['errors'];return a,a,c,None
    m=json.loads((OUT/'sample/manifest.json').read_text());models={x['case']:h.Audit(Path(x['path'])) for x in m['samples']}
    for a in models.values():q=a.run();assert not q['errors'],q['errors']
    return models['control_lowgrain146'],models['candidate146'],c,m


class Connected146(unittest.TestCase):
    def test_pair_macro_changes_geometry_without_moving_XY(self):
        a,b,c,m=pair();old,new=attr(a,'POSITION'),attr(b,'POSITION');delta=new[:,2].astype(float)-old[:,2];self.assertGreater(float(delta.max()),.0002);self.assertGreaterEqual(float(delta.min()),0);self.assertGreater(int(np.count_nonzero(delta)),1500);self.assertLessEqual(float(delta.max()),c['first_height']+c['second_height']+float(np.spacing(np.float32(4.5))));self.assertTrue(np.array_equal(old[:,:2],new[:,:2]));i=np.rint((old[:,:2].astype(float)-[c['tile_bounds'][0],c['tile_bounds'][2]])/.000375).astype(int)
        with np.load(OUT/'sample/connected-fields146.npz',allow_pickle=False) as f:
            self.assertTrue(np.array_equal(old,f['control'][i[:,1],i[:,0]]));self.assertTrue(np.array_equal(new,f['candidate'][i[:,1],i[:,0]]));self.assertLessEqual(float(abs(delta-f['macro'][i[:,1],i[:,0]]).max()),float(np.spacing(np.float32(4.5))))
        for key in ['TEXCOORD_0','TEXCOORD_1','TEXCOORD_2','TEXCOORD_3']:self.assertTrue(np.array_equal(attr(a,key),attr(b,key)))

    def test_independent_multiscale_composition(self):
        _,_,c,m=pair()
        with np.load(c['source_fields'],allow_pickle=False) as f:original=f['candidate'];substrate=f['substrate']
        with np.load(OUT/'sample/connected-fields146.npz',allow_pickle=False) as f:control=f['control'];candidate=f['candidate'];macro=f['macro'];first=f['first_mask'];second=f['second_mask']
        rng=np.random.default_rng(c['macro_seed']);n=original.shape[0];maps=[]
        for size in (37,89):maps.append(np.asarray(Image.fromarray(rng.random((size,size)).astype('<f4')).resize((n,n),Image.Resampling.BILINEAR),dtype=float)-.5)
        jitter=c['boundary_jitter']*(.7*maps[0]+.3*maps[1]);expected=[]
        for vertices in c['ledge_polygons']:
            distance=np.zeros((n,n),float)
            # Independent scalar parity and nearest segment on all321x321 witnesses.
            for iy in range(n):
                for ix in range(n):
                    px,py=ix/(n-1),iy/(n-1);inside=False;closest=float('inf')
                    for A,B in zip(vertices,vertices[1:]+vertices[:1]):
                        dx,dy=B[0]-A[0],B[1]-A[1];u=max(0.,min(1.,((px-A[0])*dx+(py-A[1])*dy)/(dx*dx+dy*dy)));closest=min(closest,((px-A[0]-u*dx)**2+(py-A[1]-u*dy)**2)**.5)
                        if (A[1]>py)!=(B[1]>py) and px<A[0]+(py-A[1])*dx/dy:inside=not inside
                    distance[iy,ix]=closest if inside else -closest
            w=np.clip(.5+(distance+jitter)/c['edge_width'],0,1);expected.append(w*w*(3-2*w))
        a,b=expected;expected_macro=c['first_height']*a+c['second_height']*b;self.assertLess(float(abs(first-a).max()),1e-12);self.assertLess(float(abs(second-b).max()),1e-12);self.assertLess(float(abs(macro-expected_macro).max()),1e-14);base=4.5+substrate.astype(float);expected_low=base+c['grain_gain']*(original[:,:,2].astype(float)-base);self.assertTrue(np.array_equal(control[:,:,2],expected_low.astype('<f4')));self.assertTrue(np.array_equal(candidate[:,:,2],(expected_low+expected_macro).astype('<f4')));self.assertTrue(np.array_equal(control[:,:,:2],original[:,:,:2]));self.assertTrue(np.array_equal(candidate[:,:,:2],original[:,:,:2]));self.assertGreater(float((a>.5).mean()),.1);self.assertGreater(float(macro.max()),.001);self.assertEqual(m['grain_record_count'],5866);self.assertEqual(sha(c['source_grain_records']),m['source_grain_records_sha256'])

    def test_whole_document_and_BIN_preservation_both_cases(self):
        a,b,c,m=pair();od,ob=rd(c['source_model']);op=od['meshes'][0]['primitives'][0]
        for model in (a,b):
            nd,nb=rd(model.path);normalized=copy.deepcopy(nd);record=normalized['asset']['extras'].pop('connected146');self.assertEqual(record['source_model_sha256'],sha(c['source_model']));self.assertEqual(record['trial_sha256'],sha(OUT/'connected-trial146.json'));data=bytearray(nb)
            for key in ['POSITION','NORMAL','TANGENT']:
                ai=op['attributes'][key];normalized['accessors'][ai]=od['accessors'][ai];v=od['bufferViews'][od['accessors'][ai]['bufferView']];offset=v.get('byteOffset',0)+od['accessors'][ai].get('byteOffset',0);length=v['byteLength'];data[offset:offset+length]=ob[offset:offset+length]
            self.assertEqual(normalized,od);self.assertEqual(bytes(data),ob);self.assertEqual(len(nb),len(ob));self.assertEqual(model.stats['triangles'],204800);self.assertEqual(model.stats['degenerate_triangles'],0)
            oldpos=values(od,ob,op['attributes']['POSITION']);self.assertTrue(np.array_equal(oldpos[:,:2],attr(model,'POSITION')[:,:2]))

    def test_indexed_normals_tangents_both_cases(self):
        a,b,_,_=pair()
        for model in (a,b):
            p=model.doc['meshes'][0]['primitives'][0];ids=np.asarray(model.accessor(p['indices'])[1]).reshape(-1,3);pos=attr(model,'POSITION')[ids].astype(float);n=attr(model,'NORMAL')[ids].astype(float);t=attr(model,'TANGENT')[ids].astype(float);uv=attr(model,'TEXCOORD_0')[ids].astype(float);e1,e2=pos[:,1]-pos[:,0],pos[:,2]-pos[:,0];face=np.cross(e1,e2);self.assertTrue(np.all(face[:,2]>0));self.assertTrue(np.all(np.sum(face[:,None,:]*n,axis=2)>0));self.assertLess(float(abs(np.linalg.norm(n,axis=2)-1).max()),2e-6);self.assertLess(float(abs(np.linalg.norm(t[:,:,:3],axis=2)-1).max()),2e-6);self.assertLess(float(abs(np.sum(n*t[:,:,:3],axis=2)).max()),2e-6);d1,d2=uv[:,1]-uv[:,0],uv[:,2]-uv[:,0];det=d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0];gt=(e1*d2[:,1,None]-e2*d1[:,1,None])/det[:,None];gb=(e2*d1[:,0,None]-e1*d2[:,0,None])/det[:,None];pr=gt[:,None,:]-n*np.sum(n*gt[:,None,:],axis=2)[:,:,None];pr/=np.linalg.norm(pr,axis=2)[:,:,None];self.assertGreater(float(np.sum(pr*t[:,:,:3],axis=2).min()),.99999);self.assertTrue(np.all(np.sum(np.cross(n,t[:,:,:3])*gb[:,None,:],axis=2)*t[:,:,3]>0))

    def test_frozen_inputs_images_and_hashes(self):
        a,b,c,m=pair()
        for p,v in {**c['frozen_inputs'],**c['sources']}.items():self.assertEqual(sha(p),v,p)
        self.assertEqual(sha(T/'build_connected146.py'),m['generator_sha256']);self.assertEqual(sha(T/'surface_connected146.py'),m['surface_sha256']);self.assertEqual(sha(OUT/'claim.json'),m['claim_sha256']);self.assertEqual(sha(OUT/'connected-trial146.json'),m['trial_config_sha256'])
        for row in m['samples']:self.assertEqual(sha(row['path']),row['sha256'])
        for model in (a,b):
            for im in model.doc['images']:
                v=model.doc['bufferViews'][im['bufferView']];raw=model.buffers[v.get('buffer',0)][v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]
                with Image.open(io.BytesIO(raw)) as image:image.load()

    def test_native_pair_and_source_same_scene_PBR(self):
        _,_,c,m=pair();prior=json.loads(Path(c['source_delivery']).read_text())['capture']
        for row in m['samples']:
            folder=OUT/('capture-'+row['case']);cap=json.loads((folder/'manifest.json').read_text());p=json.loads((folder/'probes146.json').read_text());self.assertEqual(cap['scene'],prior['scene']);self.assertEqual(cap['model_sha256'],row['sha256']);self.assertEqual(sha(cap['render']),cap['render_sha256']);self.assertEqual(cap['adapter_sha256'],sha(T/'render_connected146.py'));self.assertEqual(p['polygons'],204800);self.assertEqual(p['normal_UV'],'UVMap.003');self.assertEqual(p['texture_UV'],'UVMap.003');self.assertEqual(p['normal_dimensions'],[1024,1024]);self.assertEqual(p['normal_color_space'],'Non-Color');self.assertAlmostEqual(p['normal_strength'],1.65,delta=1e-6);self.assertTrue(p['whole_bounding_box_inside_frame']);self.assertLess(p['max_imported_UV3_error'],3e-5)
            with Image.open(cap['render']) as image:image.load();self.assertEqual(image.size,(800,800))


if __name__=='__main__':
    names=['test_pair_macro_changes_geometry_without_moving_XY'] if RED else [n for n in unittest.defaultTestLoader.getTestCaseNames(Connected146) if not ('--resources' in sys.argv and 'native_pair' in n)];sys.exit(not unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(Connected146(n) for n in names)).wasSuccessful())
