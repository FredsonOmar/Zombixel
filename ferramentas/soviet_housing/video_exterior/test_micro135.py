"""135 offline geometry/recipe/preservation QA; not visual or runtime acceptance."""
from pathlib import Path
from functools import lru_cache
import copy,hashlib,json,runpy,sys,unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment135'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();RED='--baseline' in sys.argv
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:h=runpy.run_path(str(Path(__file__).with_name('test_panel96.py')))['h']
finally:sys.argv=saved
rd=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')))['read']


def attr(a,k):return np.asarray(a.accessor(a.doc['meshes'][0]['primitives'][0]['attributes'][k])[1])


@lru_cache(None)
def pair():
    c=json.loads((OUT/'claim.json').read_text());a=h.Audit(Path(c['source132_model']));result=a.run();assert not result['errors'],result['errors'];b=a if RED else h.Audit(OUT/'sample/candidate135.glb')
    if not RED:result=b.run();assert not result['errors'],result['errors']
    return a,b,c


def weights3():
    rows=[]
    for i in range(3):
        for j in range(3-i):
            coords=[(i,j),(i+1,j),(i,j+1)];rows.append([[1-(u+v)/3,u/3,v/3] for u,v in coords])
            if i+j<2:
                coords=[(i+1,j),(i+1,j+1),(i,j+1)];rows.append([[1-(u+v)/3,u/3,v/3] for u,v in coords])
    return np.array(rows)


@lru_cache(None)
def reconstructed():
    a,b,c=pair();p=a.doc['meshes'][0]['primitives'][0];ids=np.asarray(a.accessor(p['indices'])[1]).reshape(-1,3);prefix=c['outside_triangle_count'];parent=attr(a,'POSITION')[ids][prefix:].astype(float);w=weights3();base=np.einsum('sck,fkd->fscd',w,parent).reshape(-1,3);field=np.load(c['source134_height'],allow_pickle=False).astype(float);x0,x1,y0,y1=c['atlas_bounds'];H,W=field.shape;gx=np.clip((base[:,0]-x0)/(x1-x0)*W-.5,0,W-1);gy=np.clip((base[:,1]-y0)/(y1-y0)*H-.5,0,H-1);ix=np.minimum(gx.astype(int),W-2);iy=np.minimum(gy.astype(int),H-2);u=gx-ix;v=gy-iy;sample=field[iy,ix]*(1-u)*(1-v)+field[iy,ix+1]*u*(1-v)+field[iy+1,ix]*(1-u)*v+field[iy+1,ix+1]*u*v;delta=sample*c['height_conversion_gain'];expected=base.copy();expected[:,2]+=delta
    bounds=[base[:,0].min(),base[:,0].max(),base[:,1].min(),base[:,1].max()]
    edge_distance=np.minimum.reduce((base[:,0]-bounds[0],bounds[1]-base[:,0],base[:,1]-bounds[2],bounds[3]-base[:,1]))
    delta*=np.clip(edge_distance/c['geometry_edge_fade_width'],0,1)
    expected=base.copy();expected[:,2]+=delta
    return base,delta,expected.astype('<f4'),ids


class Micro135(unittest.TestCase):
    def test_finer_geometry_contract_is_not_previous_normal_only_mesh(self):
        _,b,c=pair();p=b.doc['meshes'][0]['primitives'][0];count=b.doc['accessors'][p['indices']]['count']//3;self.assertEqual(count,c['predeclared_QA']['expected_total_triangles'])

    def test_exported_height_is_actual_saved134field_on132geometry(self):
        a,b,c=pair();base,delta,expected,ids=reconstructed();offset=c['outside_triangle_count']*3;actual=attr(b,'POSITION')[offset:];self.assertTrue(np.array_equal(actual,expected))
        q=c['predeclared_QA'];self.assertGreater(float(delta.max()),q['min_positive_delta_max']);self.assertLess(float(delta.min()),-q['min_negative_delta_abs_max']);self.assertLess(float(abs(delta).max()),q['max_height_delta_abs'])
        self.assertGreater(int(np.sum(actual[:,2]!=base[:,2].astype('<f4'))),50000)
        self.assertTrue(np.array_equal(actual[:,:2],base[:,:2].astype('<f4')))
        tri=actual.reshape(-1,3,3).astype(float)
        for i,j in ((0,1),(1,2),(2,0)):self.assertLess(float(np.linalg.norm(tri[:,i,:2]-tri[:,j,:2],axis=1).max()),q['max_xy_fine_edge'])
        for k in ('TEXCOORD_0','TEXCOORD_1','TEXCOORD_2'):
            parent=attr(a,k)[ids][c['outside_triangle_count']:].astype(float);expectedUV=np.einsum('sck,fkd->fscd',weights3(),parent).reshape(-1,2).astype('<f4');self.assertTrue(np.array_equal(attr(b,k)[offset:],expectedUV))

    def test_all_outside_corners_old_images_and_material_exact_no_double_normal(self):
        a,b,c=pair();prefix=c['outside_triangle_count']*3
        for k in a.doc['meshes'][0]['primitives'][0]['attributes']:self.assertTrue(np.array_equal(attr(a,k)[:prefix],attr(b,k)[:prefix]),k)
        self.assertEqual(b.doc['materials'],a.doc['materials']);self.assertEqual(len(b.doc['materials']),1);self.assertEqual(len(b.doc['images']),3);self.assertNotIn('TEXCOORD_3',b.doc['meshes'][0]['primitives'][0]['attributes'])
        old,ob=rd(c['source132_model']);new,nb=rd(OUT/'sample/candidate135.glb');norm=copy.deepcopy(new);norm['meshes'][0]['primitives']=old['meshes'][0]['primitives'];self.assertEqual(len(new['accessors']),len(old['accessors'])+7);self.assertEqual(len(new['bufferViews']),len(old['bufferViews'])+7);norm['accessors']=norm['accessors'][:-7];norm['bufferViews']=norm['bufferViews'][:-7];norm['buffers']=old['buffers'];self.assertEqual(norm,old);self.assertEqual(nb[:len(ob)],ob)

    def test_fine_winding_and_tangent_frame_and_zero_displacement_boundary(self):
        a,b,c=pair();offset=c['outside_triangle_count']*3;pos=attr(b,'POSITION')[offset:].astype(float);tri=pos.reshape(-1,3,3);uv=attr(b,'TEXCOORD_0')[offset:].astype(float).reshape(-1,3,2);n=attr(b,'NORMAL')[offset:].astype(float).reshape(-1,3,3);t=attr(b,'TANGENT')[offset:].astype(float).reshape(-1,3,4);e1=tri[:,1]-tri[:,0];e2=tri[:,2]-tri[:,0];face=np.cross(e1,e2);self.assertTrue(np.all(face[:,2]>0));self.assertTrue(np.all(np.sum(face[:,None,:]*n,axis=2)>0));self.assertEqual(b.stats['degenerate_triangles'],0)
        self.assertLess(float(abs(np.linalg.norm(n,axis=2)-1).max()),2e-6);self.assertLess(float(abs(np.linalg.norm(t[:,:,:3],axis=2)-1).max()),2e-6);self.assertLess(float(abs(np.sum(n*t[:,:,:3],axis=2)).max()),2e-6)
        d1=uv[:,1]-uv[:,0];d2=uv[:,2]-uv[:,0];det=d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0];self.assertTrue(np.all(det>0));gt=(e1*d2[:,1,None]-e2*d1[:,1,None])/det[:,None];gb=(e2*d1[:,0,None]-e1*d2[:,0,None])/det[:,None];proj=gt[:,None,:]-n*np.sum(n*gt[:,None,:],axis=2)[:,:,None];proj/=np.linalg.norm(proj,axis=2)[:,:,None];self.assertGreater(float(np.sum(proj*t[:,:,:3],axis=2).min()),.99999);self.assertTrue(np.all(np.sum(np.cross(n,t[:,:,:3])*gb[:,None,:],axis=2)*t[:,:,3]>0))
        base,delta,expected,_=reconstructed();x0,x1,y0,y1=c['finish_bounds'];edge=(base[:,0]<=x0+1e-6)|(base[:,0]>=x1-1e-6)|(base[:,1]<=y0+1e-6)|(base[:,1]>=y1-1e-6);self.assertGreater(int(edge.sum()),1000);self.assertLess(float(abs(delta[edge]).max()),c['predeclared_QA']['geometry_boundary_fit_tolerance'])

    def test_frozen_sources_old_reference_and_actual_model(self):
        c=json.loads((OUT/'claim.json').read_text())
        for p,v in c['frozen_inputs'].items():self.assertEqual(sha(p),v,p)
        m=json.loads((OUT/'sample/manifest.json').read_text());self.assertEqual(sha(m['path']),m['sha256']);self.assertEqual(sha(Path(__file__).with_name('build_micro135.py')),m['generator_sha256'])
        with Image.open(c['reference']) as im:im.load();self.assertEqual(im.size,(1774,887))

    def test_reimported_actual_close_has_frozen132presentation_base_normal(self):
        c=json.loads((OUT/'claim.json').read_text());control=json.loads(Path(c['source132_delivery']).read_text())['capture'];new=json.loads((OUT/'capture-after/manifest.json').read_text());self.assertEqual(new['scene'],control['scene']);self.assertEqual(new['normal_strength'],control['normal_strength']);self.assertEqual(new['normal_image'],control['normal_image']);self.assertEqual(sha(new['model']),new['model_sha256']);self.assertEqual(sha(new['render']),new['render_sha256']);self.assertEqual(sha(Path(__file__).with_name('render_micro135.py')),new['adapter_sha256'])
        with Image.open(new['render']) as im:im.load();self.assertEqual(im.size,(800,800))


if __name__=='__main__':
    names=['test_finer_geometry_contract_is_not_previous_normal_only_mesh'] if RED else [n for n in unittest.defaultTestLoader.getTestCaseNames(Micro135) if not ('--resources' in sys.argv and 'reimported_actual_close' in n)]
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(Micro135(n) for n in names)).wasSuccessful())
