"""133 connected-cap local resource QA, not aesthetic/runtime acceptance."""
from pathlib import Path
from functools import lru_cache
import copy,hashlib,json,runpy,sys,unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment133'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();RED='--baseline' in sys.argv
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:h=runpy.run_path(str(Path(__file__).with_name('test_panel96.py')))['h']
finally:sys.argv=saved
rd=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')))['read']


def attr(a,k):return np.asarray(a.accessor(a.doc['meshes'][0]['primitives'][0]['attributes'][k])[1])


@lru_cache(None)
def pair():
    c=json.loads((OUT/'claim.json').read_text());old=h.Audit(Path(c['source_model']));selfcheck=old.run();assert not selfcheck['errors'],selfcheck['errors']
    new=old if RED else h.Audit(OUT/'sample/candidate133.glb')
    if not RED:result=new.run();assert not result['errors'],result['errors']
    return old,new,c


def mask(xy,bounds):
    x0,x1,y0,y1=[float(np.float32(v)) for v in bounds]
    return (xy[:,0]>=x0)&(xy[:,0]<=x1)&(xy[:,1]>=y0)&(xy[:,1]<=y1)


class Local133(unittest.TestCase):
    def test_two_cap_facets_have_both_signed_variation_and_keep_rims(self):
        a,b,c=pair();old=attr(a,'POSITION');new=attr(b,'POSITION');delta=new[:,2].astype(float)-old[:,2];q=c['predeclared_QA']
        self.assertGreater(float(delta.max()),q['min_positive_delta_max']);self.assertLess(float(delta.min()),-q['min_negative_delta_abs_max']);self.assertLessEqual(float(abs(delta).max()),q['max_absolute_delta'])
        self.assertGreater(int(np.sum(delta!=0)),q['min_changed_corners']);self.assertLess(float(np.mean(delta!=0)),q['max_changed_fraction'])
        local=mask(old[:,:2],c['position_envelope']);self.assertTrue(np.array_equal(old[~local],new[~local]));self.assertTrue(np.array_equal(old[:,:2],new[:,:2]))
        records=json.loads(Path(c['recovered_recipe']).read_text())['records'];allowed=np.zeros(len(old),bool)
        for patch in c['face_patches']:
            row=records[patch['source127_record_index']];x=old[:,0].astype(float)-row['center'][0];y=old[:,1].astype(float)-row['center'][1];s,co=np.sin(row['angle']),np.cos(row['angle']);u=(x*co+y*s)/row['radii'][0];v=(-x*s+y*co)/row['radii'][1];distance=np.full(len(old),-100.)
            for phase,denom in zip(row['phases'],row['denominators']):distance=np.maximum(distance,(u*np.cos(phase)+v*np.sin(phase))/denom)
            allowed|=(distance<q['original_side_ramp_distance_threshold'])&(old[:,2]>4.5025)&(abs(u)<.8)&(abs(v)<.8)
        self.assertTrue(np.array_equal(old[~allowed],new[~allowed]));self.assertLess(float(new[:,2].max()),q['max_sampled_z'])
        xy,index,inverse=np.unique(old[:,:2],axis=0,return_index=True,return_inverse=True);self.assertTrue(np.array_equal(delta,delta[index][inverse]))

    def test_connected_face_network_has_zero_boundary_no_gap_channels(self):
        from collections import Counter
        c=json.loads((OUT/'claim.json').read_text());m=json.loads((OUT/'sample/manifest.json').read_text())
        self.assertEqual(len(m['connected_cap_patches']),2)
        for patch in m['connected_cap_patches']:
            points=np.array(patch['connected_patch_uv_delta']);tri=np.array(patch['triangles']);self.assertEqual(len(points),13);self.assertEqual(len(tri),16)
            xy=points[tri,:2];e1=xy[:,1]-xy[:,0];e2=xy[:,2]-xy[:,0]
            area=e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0];self.assertTrue(np.all(area>0))
            edges=Counter(tuple(sorted((int(a),int(b)))) for row in tri for a,b in zip(row,np.roll(row,-1)))
            self.assertTrue(all(n in (1,2) for n in edges.values()));boundary={p for edge,n in edges.items() if n==1 for p in edge};self.assertEqual(boundary,set(range(8)));self.assertTrue(np.all(points[list(boundary),2]==0))
            self.assertEqual(len(points)-len(edges)+len(tri),1)
            visited={0}
            while True:
                expanded=visited|{b for a,b in edges if a in visited}|{a for a,b in edges if b in visited}
                if expanded==visited:break
                visited=expanded
            self.assertEqual(visited,set(range(len(points))))

    def test_outside_attributes_material_maps_indices_and_old_BIN_exact(self):
        a,b,c=pair();xy=attr(a,'POSITION')[:,:2];outside=~mask(xy,c['frame_envelope'])
        for k in ('NORMAL','TANGENT'):self.assertTrue(np.array_equal(attr(a,k)[outside],attr(b,k)[outside]),k)
        old,ob=rd(c['source_model']);new,nb=rd(OUT/'sample/candidate133.glb');norm=copy.deepcopy(new)
        for k in ('POSITION','NORMAL','TANGENT'):norm['meshes'][0]['primitives'][0]['attributes'][k]=old['meshes'][0]['primitives'][0]['attributes'][k]
        self.assertEqual(len(new['accessors']),len(old['accessors'])+3);self.assertEqual(len(new['bufferViews']),len(old['bufferViews'])+3)
        norm['accessors']=norm['accessors'][:-3];norm['bufferViews']=norm['bufferViews'][:-3];norm['buffers']=old['buffers'];self.assertEqual(norm,old);self.assertEqual(nb[:len(ob)],ob)

    def test_actual_normals_tangents_winding_and_UV_frames(self):
        _,a,_=pair();p=a.doc['meshes'][0]['primitives'][0];pos=attr(a,'POSITION').astype(float);n=attr(a,'NORMAL').astype(float);t=attr(a,'TANGENT').astype(float);uv=attr(a,'TEXCOORD_0').astype(float);ids=np.asarray(a.accessor(p['indices'])[1]).reshape(-1,3);tri=pos[ids]
        self.assertEqual(len(ids),368000);self.assertEqual(a.stats['degenerate_triangles'],0)
        self.assertLess(float(abs(np.linalg.norm(n,axis=1)-1).max()),2e-6);self.assertLess(float(abs(np.linalg.norm(t[:,:3],axis=1)-1).max()),2e-6);self.assertLess(float(abs(np.sum(n*t[:,:3],axis=1)).max()),2e-6)
        e1=tri[:,1]-tri[:,0];e2=tri[:,2]-tri[:,0];face=np.cross(e1,e2);self.assertTrue(np.all(face[:,2]>0));self.assertTrue(np.all(np.sum(face[:,None,:]*n[ids],axis=2)>0))
        d1=uv[ids[:,1]]-uv[ids[:,0]];d2=uv[ids[:,2]]-uv[ids[:,0]];det=d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0];self.assertTrue(np.all(det>0))
        gt=(e1*d2[:,1,None]-e2*d1[:,1,None])/det[:,None];gb=(e2*d1[:,0,None]-e1*d2[:,0,None])/det[:,None]
        proj=gt[:,None,:]-n[ids]*np.sum(n[ids]*gt[:,None,:],axis=2)[:,:,None];proj/=np.linalg.norm(proj,axis=2)[:,:,None]
        self.assertGreater(float(np.sum(proj*t[ids,:3],axis=2).min()),.99999);self.assertTrue(np.all(np.sum(np.cross(n[ids],t[ids,:3])*gb[:,None,:],axis=2)*t[ids,3]>0))

    def test_frozen_inputs_model_and_STOP(self):
        c=json.loads((OUT/'claim.json').read_text())
        for p,v in c['frozen_inputs'].items():self.assertEqual(sha(p),v,p)
        m=json.loads((OUT/'sample/manifest.json').read_text());self.assertEqual(sha(m['path']),m['sha256']);self.assertEqual(sha(Path(__file__).with_name('build_local133.py')),m['generator_sha256'])

    def test_actual_matched_local_renders(self):
        c=json.loads((OUT/'claim.json').read_text());d=json.loads(Path(c['source_delivery']).read_text());old=d['capture'];new=json.loads((OUT/'capture-after/manifest.json').read_text())
        self.assertEqual(old['scene'],new['scene']);self.assertEqual(old['normal_strength'],new['normal_strength']);self.assertEqual(old['normal_image'],new['normal_image'])
        self.assertEqual(sha(new['model']),new['model_sha256']);self.assertEqual(sha(new['render']),new['render_sha256']);self.assertEqual(sha(Path(__file__).with_name('render_local133.py')),new['adapter_sha256'])
        with Image.open(new['render']) as im:im.load();self.assertEqual(im.size,(800,800))



if __name__=='__main__':
    names=['test_two_cap_facets_have_both_signed_variation_and_keep_rims'] if RED else [n for n in unittest.defaultTestLoader.getTestCaseNames(Local133) if not ('--resources' in sys.argv and 'matched_local_renders' in n)]
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(Local133(n) for n in names)).wasSuccessful())
