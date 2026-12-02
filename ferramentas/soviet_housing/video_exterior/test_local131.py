"""131 localized resource QA; no aesthetic/runtime approval from GREEN."""
from pathlib import Path
from functools import lru_cache
import copy,hashlib,json,runpy,sys,unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment131'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();RED='--baseline' in sys.argv
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:h=runpy.run_path(str(Path(__file__).with_name('test_panel96.py')))['h']
finally:sys.argv=saved
rd=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')))['read']


def attr(a,k):return np.asarray(a.accessor(a.doc['meshes'][0]['primitives'][0]['attributes'][k])[1])


@lru_cache(None)
def pair():
    c=json.loads((OUT/'claim.json').read_text());old=h.Audit(Path(c['source_model']));selfcheck=old.run();assert not selfcheck['errors'],selfcheck['errors']
    new=old if RED else h.Audit(OUT/'sample/candidate131.glb')
    if not RED:result=new.run();assert not result['errors'],result['errors']
    return old,new,c


def mask(xy,bounds):
    x0,x1,y0,y1=bounds;return (xy[:,0]>=x0)&(xy[:,0]<=x1)&(xy[:,1]>=y0)&(xy[:,1]<=y1)


class Local131(unittest.TestCase):
    def test_short_face_cuts_only_lower_local_region_and_keep_peak(self):
        a,b,c=pair();old=attr(a,'POSITION');new=attr(b,'POSITION');cut=old[:,2].astype(float)-new[:,2];q=c['predeclared_QA'];local=mask(old[:,:2],c['position_envelope'])
        self.assertGreater(float(cut.max()),q['min_cut_max']);self.assertGreaterEqual(float(cut.min()),0);self.assertLessEqual(float(cut.max()),q['max_cut'])
        self.assertGreater(int(np.sum(cut>0)),q['min_changed_corners']);self.assertLess(float(np.mean(cut>0)),q['max_changed_fraction'])
        self.assertEqual(float(old[local,2].max()),float(new[local,2].max()));self.assertTrue(np.array_equal(old[~local],new[~local]));self.assertTrue(np.array_equal(old[:,:2],new[:,:2]))
        xy,idx,inverse=np.unique(old[:,:2],axis=0,return_index=True,return_inverse=True);self.assertTrue(np.array_equal(cut,cut[idx][inverse]))

    def test_outside_attributes_material_maps_indices_and_old_BIN_exact(self):
        a,b,c=pair();xy=attr(a,'POSITION')[:,:2];outside=~mask(xy,c['normal_tangent_envelope'])
        for k in ('NORMAL','TANGENT'):self.assertTrue(np.array_equal(attr(a,k)[outside],attr(b,k)[outside]),k)
        old,ob=rd(c['source_model']);new,nb=rd(OUT/'sample/candidate131.glb');norm=copy.deepcopy(new)
        for k in ('POSITION','NORMAL','TANGENT'):norm['meshes'][0]['primitives'][0]['attributes'][k]=old['meshes'][0]['primitives'][0]['attributes'][k]
        self.assertEqual(len(new['accessors']),len(old['accessors'])+3);self.assertEqual(len(new['bufferViews']),len(old['bufferViews'])+3)
        norm['accessors']=norm['accessors'][:-3];norm['bufferViews']=norm['bufferViews'][:-3];norm['buffers']=old['buffers'];self.assertEqual(norm,old);self.assertEqual(nb[:len(ob)],ob)

    def test_actual_normals_tangents_winding_and_UV_frames(self):
        _,a,_=pair();p=a.doc['meshes'][0]['primitives'][0];pos=attr(a,'POSITION').astype(float);n=attr(a,'NORMAL').astype(float);t=attr(a,'TANGENT').astype(float);uv=attr(a,'TEXCOORD_0').astype(float);ids=np.asarray(a.accessor(p['indices'])[1]).reshape(-1,3);tri=pos[ids]
        self.assertEqual(len(ids),320000);self.assertEqual(a.stats['degenerate_triangles'],0)
        self.assertLess(float(abs(np.linalg.norm(n,axis=1)-1).max()),2e-6);self.assertLess(float(abs(np.linalg.norm(t[:,:3],axis=1)-1).max()),2e-6);self.assertLess(float(abs(np.sum(n*t[:,:3],axis=1)).max()),2e-6)
        e1=tri[:,1]-tri[:,0];e2=tri[:,2]-tri[:,0];face=np.cross(e1,e2);self.assertTrue(np.all(face[:,2]>0));self.assertTrue(np.all(np.sum(face[:,None,:]*n[ids],axis=2)>0))
        d1=uv[ids[:,1]]-uv[ids[:,0]];d2=uv[ids[:,2]]-uv[ids[:,0]];det=d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0];self.assertTrue(np.all(det>0))
        gt=(e1*d2[:,1,None]-e2*d1[:,1,None])/det[:,None];gb=(e2*d1[:,0,None]-e1*d2[:,0,None])/det[:,None]
        proj=gt[:,None,:]-n[ids]*np.sum(n[ids]*gt[:,None,:],axis=2)[:,:,None];proj/=np.linalg.norm(proj,axis=2)[:,:,None]
        self.assertGreater(float(np.sum(proj*t[ids,:3],axis=2).min()),.99999);self.assertTrue(np.all(np.sum(np.cross(n[ids],t[ids,:3])*gb[:,None,:],axis=2)*t[ids,3]>0))

    def test_frozen_inputs_model_and_STOP(self):
        c=json.loads((OUT/'claim.json').read_text())
        for p,v in c['frozen_inputs'].items():self.assertEqual(sha(p),v,p)
        m=json.loads((OUT/'sample/manifest.json').read_text());self.assertEqual(sha(m['path']),m['sha256']);self.assertEqual(sha(Path(__file__).with_name('build_patch131.py')),m['generator_sha256'])

    def test_actual_matched_local_renders(self):
        rows=[]
        for case in ('before','after'):
            m=json.loads((OUT/('capture-'+case)/'manifest.json').read_text());self.assertEqual(sha(m['model']),m['model_sha256']);self.assertEqual(sha(m['render']),m['render_sha256']);self.assertEqual(sha(Path(__file__).with_name('render_local131.py')),m['adapter_sha256'])
            self.assertEqual(m['scene']['samples'],128);self.assertAlmostEqual(m['normal_strength'],1.65,delta=1e-6)
            with Image.open(m['render']) as im:im.load();self.assertEqual(im.size,(800,800))
            rows.append(m)
        self.assertEqual(rows[0]['scene'],rows[1]['scene']);self.assertNotEqual(rows[0]['model_sha256'],rows[1]['model_sha256'])
        c=json.loads((OUT/'claim.json').read_text());self.assertEqual(rows[0]['model'],c['source_model']);self.assertEqual(rows[1]['model'],str(OUT/'sample/candidate131.glb'))


if __name__=='__main__':
    names=['test_short_face_cuts_only_lower_local_region_and_keep_peak'] if RED else [n for n in unittest.defaultTestLoader.getTestCaseNames(Local131) if not ('--resources' in sys.argv and 'matched_local_renders' in n)]
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(Local131(n) for n in names)).wasSuccessful())
