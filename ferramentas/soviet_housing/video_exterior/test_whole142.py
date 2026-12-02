"""142 offline tests; numerical checks and actual imports, not aesthetic/Godot approval."""
from pathlib import Path
from functools import lru_cache
import hashlib,io,json,runpy,sys,unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment142';T=Path(__file__).parent;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();RED='--baseline' in sys.argv
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:h=runpy.run_path(str(T/'test_panel96.py'))['h']
finally:sys.argv=saved
rd=runpy.run_path(str(T/'build_bulb81.py'))['read'];values=runpy.run_path(str(T/'build_patch127.py'))['values']


def attr(a,key):return np.asarray(a.accessor(a.doc['meshes'][0]['primitives'][0]['attributes'][key])[1])


@lru_cache(None)
def source():
    c=json.loads((OUT/'claim.json').read_text());d,b=rd(c['source_model']);p=d['meshes'][0]['primitives'][0];pos=values(d,b,p['attributes']['POSITION']).copy();return pos,c


@lru_cache(None)
def pair():
    c=json.loads((OUT/'claim.json').read_text());m=json.loads((OUT/'sample/manifest.json').read_text());a,b=[h.Audit(Path(row['path'])) for row in m['samples']]
    for x in (a,b):q=x.run();assert not q['errors'],q['errors']
    return a,b,c,m,np.load(OUT/'sample/fields142.npz',allow_pickle=False)


class Whole142(unittest.TestCase):
    def test_whole_field_matches_independent_recipe(self):
        surface=runpy.run_path(str(T/'surface_whole142.py'));pos,c=source()
        if RED:
            control,_,_=surface['control_grid'](pos,c);prototypes=json.loads(Path(c['source140_records']).read_text())['new140'];rows,_=surface['grain_recipe'](prototypes,c);actual=control[:,:,2]
        else:
            _,_,c,m,data=pair();control=data['control'];rows=json.loads(Path(m['grain_records']).read_text());actual=data['candidate'][:,:,2]
        old=runpy.run_path(str(T/'surface_local132.py'));base,_=old['recipe']();expected=old['evaluate'](control[:,:,:2].reshape(-1,2).astype(float),base,rows,[]).astype('<f4').reshape(actual.shape);self.assertTrue(np.array_equal(actual,expected),'Whole142 recipe differs from old140 localized/legacy-cap geometry')

    def test_control_actual_source_vertices_and_triangle_planes(self):
        _,_,c,m,data=pair();pos,_=source();control=data['control'].reshape(-1,3);q=np.rint((pos[:,:2]-[8.18,4.38])/.000375).astype(int);lo,hi,bo,to=c['global_quarter_grid_bounds'];mask=(q[:,0]>=lo)&(q[:,0]<=hi)&(q[:,1]>=bo)&(q[:,1]<=to);unique,first=np.unique(q[mask],axis=0,return_index=True);expected=pos[mask][first];actual=data['control'][unique[:,1]-bo,unique[:,0]-lo];self.assertTrue(np.array_equal(actual,expected));self.assertEqual(len(unique),m['control_geometry']['actual_source_vertex_witnesses'])
        tri=pos.reshape(-1,3,3)[data['control_source_triangle_ids'].ravel()].astype(float);a=tri[:,0];e1=tri[:,1]-a;e2=tri[:,2]-a;matrix=np.stack((e1[:,:2],e2[:,:2]),axis=2);weights=np.linalg.solve(matrix,(control[:,:2]-a[:,:2])[:,:,None])[:,:,0];z=a[:,2]+weights[:,0]*e1[:,2]+weights[:,1]*e2[:,2];grad=np.linalg.solve(np.transpose(matrix,(0,2,1)),np.column_stack((e1[:,2],e2[:,2]))[:,:,None])[:,:,0];half_ulp=np.spacing(control)/2;budget=half_ulp[:,2]+np.sum(abs(grad)*half_ulp[:,:2],axis=1)+1e-12;self.assertTrue(np.all(abs(z-control[:,2])<=budget));self.assertTrue(np.all(weights>=-.003));self.assertTrue(np.all(weights.sum(axis=1)<=1.003))

    def test_same_topology_XY_UVs_finish_and_full_unit_support(self):
        a,b,c,m,data=pair();self.assertEqual(a.doc['materials'],b.doc['materials']);self.assertEqual(a.doc['images'],b.doc['images']);self.assertEqual(a.doc['textures'],b.doc['textures']);self.assertTrue(np.array_equal(attr(a,'POSITION')[:,:2],attr(b,'POSITION')[:,:2]));self.assertFalse(np.array_equal(attr(a,'POSITION')[:,2],attr(b,'POSITION')[:,2]))
        for k in ['TEXCOORD_0','TEXCOORD_1','TEXCOORD_2','TEXCOORD_3']:self.assertTrue(np.array_equal(attr(a,k),attr(b,k)))
        for x in (a,b):self.assertEqual(x.stats['triangles'],204800);self.assertEqual(x.stats['degenerate_triangles'],0)
        effect=data['candidate'][:,:,2].astype(float)-(4.5+data['substrate']);mask=effect>c['effect_threshold_artistic'];fractions=[]
        for yi in np.array_split(np.arange(mask.shape[0]),4):
            for xi in np.array_split(np.arange(mask.shape[1]),4):fractions.append(float(mask[np.ix_(yi,xi)].mean()))
        self.assertGreater(float(mask.mean()),c['QA_min_effect_fraction']);self.assertGreater(min(fractions),c['QA_min_each_sector_fraction']);self.assertTrue(m['no_internal_support_mask']);self.assertEqual(list(data['candidate'].shape),[321,321,3]);self.assertLess(float(data['candidate'][:,:,2].max()),c['max_height_artistic']);self.assertTrue(np.isfinite(data['candidate']).all())

    def test_indexed_normals_tangents_both_cases(self):
        a,b,_,_,_=pair()
        for model in (a,b):
            p=model.doc['meshes'][0]['primitives'][0];ids=np.asarray(model.accessor(p['indices'])[1]).reshape(-1,3);pos=attr(model,'POSITION')[ids].astype(float);n=attr(model,'NORMAL')[ids].astype(float);t=attr(model,'TANGENT')[ids].astype(float);uv=attr(model,'TEXCOORD_0')[ids].astype(float);e1,e2=pos[:,1]-pos[:,0],pos[:,2]-pos[:,0];face=np.cross(e1,e2);self.assertTrue(np.all(face[:,2]>0));self.assertTrue(np.all(np.sum(face[:,None,:]*n,axis=2)>0));self.assertLess(float(abs(np.linalg.norm(n,axis=2)-1).max()),2e-6);self.assertLess(float(abs(np.linalg.norm(t[:,:,:3],axis=2)-1).max()),2e-6);self.assertLess(float(abs(np.sum(n*t[:,:,:3],axis=2)).max()),2e-6);d1,d2=uv[:,1]-uv[:,0],uv[:,2]-uv[:,0];det=d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0];gt=(e1*d2[:,1,None]-e2*d1[:,1,None])/det[:,None];gb=(e2*d1[:,0,None]-e1*d2[:,0,None])/det[:,None];projected=gt[:,None,:]-n*np.sum(n*gt[:,None,:],axis=2)[:,:,None];projected/=np.linalg.norm(projected,axis=2)[:,:,None];self.assertGreater(float(np.sum(projected*t[:,:,:3],axis=2).min()),.99999);self.assertTrue(np.all(np.sum(np.cross(n,t[:,:,:3])*gb[:,None,:],axis=2)*t[:,:,3]>0))

    def test_images_decoded_and_inputs_frozen(self):
        a,b,c,m,_=pair()
        for p,v in c['frozen_inputs'].items():self.assertEqual(sha(p),v,p)
        for row in m['samples']:self.assertEqual(sha(row['path']),row['sha256'])
        self.assertEqual(sha(T/'build_whole142.py'),m['generator_sha256']);self.assertEqual(sha(OUT/'claim.json'),m['claim_sha256'])
        for model in (a,b):
            for im in model.doc['images']:
                view=model.doc['bufferViews'][im['bufferView']];raw=model.buffers[view.get('buffer',0)][view.get('byteOffset',0):view.get('byteOffset',0)+view['byteLength']]
                with Image.open(io.BytesIO(raw)) as img:img.load()
        with Image.open(m['normal']) as im:im.load();self.assertEqual(im.size,(1024,1024))

    def test_native_imports_whole_unit_framing_and_same_scene(self):
        _,_,c,m,_=pair();control=json.loads(Path(c['source_delivery']).read_text())['capture'];scenes=[]
        for row in m['samples']:
            folder=OUT/('capture-'+row['case']);d=json.loads((folder/'manifest.json').read_text());p=json.loads((folder/'probes142.json').read_text());self.assertEqual(d['model_sha256'],row['sha256']);self.assertEqual(sha(d['render']),d['render_sha256']);self.assertEqual(d['scene'],control['scene']);scenes.append(d['scene']);self.assertEqual(p['polygons'],204800);self.assertEqual(p['normal_UV'],'UVMap.003');self.assertEqual(p['texture_UV'],'UVMap.003');self.assertEqual(p['normal_dimensions'],[1024,1024]);self.assertEqual(p['normal_color_space'],'Non-Color');self.assertAlmostEqual(p['normal_strength'],1.65,delta=1e-6);self.assertLess(p['max_imported_UV3_error'],3e-5);self.assertTrue(p['whole_bounding_box_inside_frame'])
            with Image.open(d['render']) as im:im.load();self.assertEqual(im.size,(800,800))
        self.assertEqual(scenes[0],scenes[1])


if __name__=='__main__':
    names=['test_whole_field_matches_independent_recipe'] if RED else [n for n in unittest.defaultTestLoader.getTestCaseNames(Whole142) if not ('--resources' in sys.argv and 'native_imports' in n)];sys.exit(not unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(Whole142(n) for n in names)).wasSuccessful())
