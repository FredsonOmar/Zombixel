"""132 offline analytic-refinement QA; no aesthetic/runtime approval."""
from pathlib import Path
from functools import lru_cache
import copy,hashlib,json,runpy,sys,unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment132'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();RED='--baseline' in sys.argv
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:h=runpy.run_path(str(Path(__file__).with_name('test_panel96.py')))['h']
finally:sys.argv=saved
rd=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')))['read']


def attr(a,k):return np.asarray(a.accessor(a.doc['meshes'][0]['primitives'][0]['attributes'][k])[1])


@lru_cache(None)
def pair():
    c=json.loads((OUT/'claim.json').read_text());old=h.Audit(Path(c['source_model']));result=old.run();assert not result['errors'],result['errors']
    new=old if RED else h.Audit(OUT/'sample/candidate132.glb')
    if not RED:result=new.run();assert not result['errors'],result['errors']
    p=old.doc['meshes'][0]['primitives'][0];ids=np.asarray(old.accessor(p['indices'])[1]).reshape(-1,3);pos=attr(old,'POSITION')[ids];g=np.rint((pos[:,:,:2]-[8.18,4.38])/.0015).astype(int);i0,i1,j0,j1=c['coarse_cell_bounds'];sel=((g[:,:,0]>=i0)&(g[:,:,0]<=i1)&(g[:,:,1]>=j0)&(g[:,:,1]<=j1)).all(axis=1)
    return old,new,c,ids,sel


class Refinement132(unittest.TestCase):
    def test_local_finer_grid_contract(self):
        a,b,c,ids,sel=pair();p=b.doc['meshes'][0]['primitives'][0];actual=len(b.accessor(p['indices'])[1])//3
        self.assertEqual(actual,c['predeclared_QA']['expected_total_triangles'])
        offset=int((~sel).sum())*3;fine=attr(b,'POSITION')[offset:].reshape(-1,3,3).astype(float)
        for i,j in ((0,1),(1,2),(2,0)):self.assertLess(float(np.linalg.norm(fine[:,i,:2]-fine[:,j,:2],axis=1).max()),c['predeclared_QA']['max_new_fine_edge_XY'])

    def test_original_RNG_decisions_material_and_outside_corners_preserved(self):
        a,b,c,ids,sel=pair();m=json.loads((OUT/'sample/manifest.json').read_text());recipe=json.loads(Path(m['recipe']).read_text());self.assertEqual(sha(m['recipe']),m['recipe_sha256'])
        common=[{k:g[k] for k in ('role','center','radii','height')} for g in recipe['records']];self.assertEqual(common,json.loads(Path(c['source127_manifest']).read_text())['grain_records'])
        count=int((~sel).sum())*3
        for k in a.doc['meshes'][0]['primitives'][0]['attributes']:
            self.assertTrue(np.array_equal(attr(a,k)[ids][~sel].reshape(count,-1),attr(b,k)[:count]),k)
        old,ob=rd(c['source_model']);new,nb=rd(OUT/'sample/candidate132.glb');norm=copy.deepcopy(new);norm['meshes'][0]['primitives'][0]=old['meshes'][0]['primitives'][0];self.assertEqual(len(new['accessors']),len(old['accessors'])+7);self.assertEqual(len(new['bufferViews']),len(old['bufferViews'])+7);norm['accessors']=norm['accessors'][:-7];norm['bufferViews']=norm['bufferViews'][:-7];norm['buffers']=old['buffers'];self.assertEqual(norm,old);self.assertEqual(nb[:len(ob)],ob)

    def test_analytic_result_not_just_interpolation_and_old_corners_retained(self):
        a,b,c,ids,sel=pair();offset=int((~sel).sum())*3;old=attr(a,'POSITION')[ids][sel].astype(float);fine=attr(b,'POSITION')[offset:].astype(float);parts=fine.reshape(len(old),-1,3)
        e1=old[:,1,:2]-old[:,0,:2];e2=old[:,2,:2]-old[:,0,:2];d=parts[:,:,:2]-old[:,None,0,:2];det=e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0]
        u=(d[:,:,0]*e2[:,None,1]-d[:,:,1]*e2[:,None,0])/det[:,None];v=(e1[:,None,0]*d[:,:,1]-e1[:,None,1]*d[:,:,0])/det[:,None]
        linear=old[:,None,0,2]+u*(old[:,None,1,2]-old[:,None,0,2])+v*(old[:,None,2,2]-old[:,None,0,2]);self.assertGreater(float(abs(parts[:,:,2]-linear).max()),c['predeclared_QA']['analytic_vs_old_interpolation_diff_min'])
        coarse=np.ascontiguousarray(np.unique(old.astype('<f4').reshape(-1,3),axis=0));fineunique=np.ascontiguousarray(np.unique(fine.astype('<f4'),axis=0));dt=np.dtype((np.void,12));self.assertTrue(np.isin(coarse.view(dt).ravel(),fineunique.view(dt).ravel()).all())
        oldtri=a.doc['meshes'][0]['primitives'][0]
        for k in ('TEXCOORD_0','TEXCOORD_1','TEXCOORD_2'):
            uv=attr(a,k)[ids][sel].astype(float);expected=uv[:,None,0]+u[:,:,None]*(uv[:,None,1]-uv[:,None,0])+v[:,:,None]*(uv[:,None,2]-uv[:,None,0]);actual=attr(b,k)[offset:].reshape(len(old),-1,2);self.assertLess(float(abs(actual-expected).max()),.000002)

    def test_fine_boundary_area_winding_and_frames(self):
        a,b,c,ids,sel=pair();offset=int((~sel).sum())*3;old=attr(a,'POSITION')[ids][sel].astype(float);fine=attr(b,'POSITION')[offset:].astype(float);tri=fine.reshape(-1,3,3);face=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);self.assertTrue(np.all(face[:,2]>0));self.assertAlmostEqual(float(face[:,2].sum()),float(np.cross(old[:,1]-old[:,0],old[:,2]-old[:,0])[:,2].sum()),delta=1e-8)
        # Every fine boundary vertex must remain on the old piecewise-linear edge.
        allpos=attr(a,'POSITION');g=np.rint((allpos[:,:2]-[8.18,4.38])/.0015).astype(int);z=np.zeros((401,401));z[g[:,1],g[:,0]]=allpos[:,2];xs=np.zeros(401);ys=np.zeros(401);xs[g[:,0]]=allpos[:,0];ys[g[:,1]]=allpos[:,1];i0,i1,j0,j1=c['coarse_cell_bounds'];tol=c['predeclared_QA']['geometric_boundary_fit_tolerance']
        for axis,index,other in [(0,i0,xs),(0,i1,xs),(1,j0,ys),(1,j1,ys)]:
            edge=fine[:,axis]==other[index];self.assertGreater(int(edge.sum()),100)
            expected=np.interp(fine[edge,1],ys,z[:,index]) if axis==0 else np.interp(fine[edge,0],xs,z[index,:]);self.assertLess(float(abs(fine[edge,2]-expected).max()),tol)
        n=attr(b,'NORMAL')[offset:].astype(float);t=attr(b,'TANGENT')[offset:].astype(float);uv=attr(b,'TEXCOORD_0')[offset:].reshape(-1,3,2).astype(float)
        self.assertLess(float(abs(np.linalg.norm(n,axis=1)-1).max()),2e-6);self.assertLess(float(abs(np.linalg.norm(t[:,:3],axis=1)-1).max()),2e-6);self.assertLess(float(abs(np.sum(n*t[:,:3],axis=1)).max()),2e-6)
        e1=tri[:,1]-tri[:,0];e2=tri[:,2]-tri[:,0];d1=uv[:,1]-uv[:,0];d2=uv[:,2]-uv[:,0];det=d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0];self.assertTrue(np.all(det>0));gt=(e1*d2[:,1,None]-e2*d1[:,1,None])/det[:,None];gb=(e2*d1[:,0,None]-e1*d2[:,0,None])/det[:,None];nn=n.reshape(-1,3,3);tt=t.reshape(-1,3,4);proj=gt[:,None,:]-nn*np.sum(nn*gt[:,None,:],axis=2)[:,:,None];proj/=np.linalg.norm(proj,axis=2)[:,:,None];self.assertGreater(float(np.sum(proj*tt[:,:,:3],axis=2).min()),.99999);self.assertTrue(np.all(np.sum(np.cross(nn,tt[:,:,:3])*gb[:,None,:],axis=2)*tt[:,:,3]>0));self.assertLess(float(fine[:,2].max()),c['predeclared_QA']['max_position_z'])

    def test_frozen_sources_and_actual_output(self):
        c=json.loads((OUT/'claim.json').read_text())
        for p,v in c['frozen_inputs'].items():self.assertEqual(sha(p),v,p)
        m=json.loads((OUT/'sample/manifest.json').read_text());self.assertEqual(sha(m['path']),m['sha256']);self.assertEqual(sha(Path(__file__).with_name('build_patch132.py')),m['generator_sha256']);self.assertTrue(m['coarse_witness_exact'])

    def test_actual_close_uses_same_camera_light_material(self):
        c=json.loads((OUT/'claim.json').read_text());old=json.loads(Path(c['control_capture']).read_text());new=json.loads((OUT/'capture-after/manifest.json').read_text());self.assertEqual(new['scene'],old['scene']);self.assertEqual(new['normal_strength'],old['normal_strength']);self.assertEqual(new['normal_image'],old['normal_image']);self.assertEqual(sha(new['model']),new['model_sha256']);self.assertEqual(sha(new['render']),new['render_sha256']);self.assertEqual(sha(Path(__file__).with_name('render_local132.py')),new['adapter_sha256'])
        with Image.open(new['render']) as im:im.load();self.assertEqual(im.size,(800,800))


if __name__=='__main__':
    names=['test_local_finer_grid_contract'] if RED else [n for n in unittest.defaultTestLoader.getTestCaseNames(Refinement132) if not ('--resources' in sys.argv and 'actual_close' in n)]
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(Refinement132(n) for n in names)).wasSuccessful())
