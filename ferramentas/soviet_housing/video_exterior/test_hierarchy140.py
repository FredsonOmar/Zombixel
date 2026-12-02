"""140 resource/shape-envelope QA, not appearance or engine approval."""
from pathlib import Path
from functools import lru_cache
import copy,hashlib,json,runpy,sys,unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment140';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();RED='--baseline' in sys.argv
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:h=runpy.run_path(str(Path(__file__).with_name('test_panel96.py')))['h']
finally:sys.argv=saved
rd=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')))['read']


def attr(a,k):return np.asarray(a.accessor(a.doc['meshes'][0]['primitives'][0]['attributes'][k])[1])


def mask(xy,bounds):
    x0,x1,y0,y1=bounds;return (xy[:,0]>=x0)&(xy[:,0]<=x1)&(xy[:,1]>=y0)&(xy[:,1]<=y1)


@lru_cache(None)
def pair():
    c=json.loads((OUT/'claim.json').read_text());a=h.Audit(Path(c['source_model']));q=a.run();assert not q['errors'],q['errors'];b=a if RED else h.Audit(OUT/'sample/candidate140.glb')
    if not RED:q=b.run();assert not q['errors'],q['errors']
    return a,b,c


class Hierarchy140(unittest.TestCase):
    def test_size_hierarchy_changes_relief_without_extra_topology(self):
        a,b,c=pair();old=attr(a,'POSITION');new=attr(b,'POSITION');delta=new[:,2].astype(float)-old[:,2];q=c['predeclared_QA'];self.assertGreater(float(delta.max()),q['min_positive_delta_max']);self.assertLess(float(delta.min()),-q['min_negative_delta_abs_max']);self.assertLess(float(abs(delta).max()),q['max_absolute_deltaZ']);self.assertGreater(int(np.sum(delta!=0)),q['min_changed_corners']);self.assertLess(float(np.mean(delta!=0)),q['max_changed_fraction']);self.assertEqual(float(new[:,2].max()),float(old[:,2].max()));self.assertTrue(np.array_equal(old[:,:2],new[:,:2]));outside=~mask(old[:,:2].astype(float),c['position_envelope']);self.assertTrue(np.array_equal(old[outside],new[outside]))
        unique,index,inverse=np.unique(old[:,:2],axis=0,return_index=True,return_inverse=True);self.assertTrue(np.array_equal(delta,delta[index][inverse]))

    def test_whole_document_and_old_BIN_exact_except_three_attribute_refs(self):
        a,b,c=pair();old,ob=rd(c['source_model']);new,nb=rd(OUT/'sample/candidate140.glb');normalized=copy.deepcopy(new)
        for p,prior in zip(normalized['meshes'][0]['primitives'],old['meshes'][0]['primitives']):
            for key in ('POSITION','NORMAL','TANGENT'):p['attributes'][key]=prior['attributes'][key]
        self.assertEqual(len(new['accessors']),len(old['accessors'])+3);self.assertEqual(len(new['bufferViews']),len(old['bufferViews'])+3);normalized['accessors']=normalized['accessors'][:-3];normalized['bufferViews']=normalized['bufferViews'][:-3];normalized['buffers']=old['buffers'];self.assertEqual(normalized,old);self.assertEqual(nb[:len(ob)],ob)
        outside=~mask(attr(a,'POSITION')[:,:2].astype(float),c['frame_envelope'])
        for key in ('NORMAL','TANGENT'):self.assertTrue(np.array_equal(attr(a,key)[outside],attr(b,key)[outside]),key)
        for key in ('POSITION','NORMAL','TANGENT'):self.assertEqual(new['meshes'][0]['primitives'][0]['attributes'][key],new['meshes'][0]['primitives'][1]['attributes'][key])

    def test_hierarchy_retains_nominal_area_budget_and_reduces_size_height(self):
        a,b,c=pair();report=json.loads((OUT/'sample/hierarchy-records140.json').read_text());old=report['old139'];new=report['new140'];families=report['families'];source=json.loads(Path(c['source139_records']).read_text())['new139'];self.assertEqual(old,source);self.assertEqual(len(old),85);self.assertEqual(len(families),85);self.assertEqual([f['parent'] for f in families],old);self.assertGreater(len(new),200)
        for index,family in enumerate(families):
            parent=old[index];children=family['children'];self.assertEqual(family['retained'],index%7==0);area=parent['radii'][0]*parent['radii'][1];childarea=sum(x['radii'][0]*x['radii'][1] for x in children);self.assertAlmostEqual(childarea/area,1,delta=1e-12)
            if family['retained']:self.assertEqual(children,[parent])
            else:
                self.assertIn(len(children),[3,4,5])
                xy=np.asarray([x['center'] for x in children])-np.asarray(parent['center']);ss,co=np.sin(parent['angle']),np.cos(parent['angle']);u=(xy[:,0]*co+xy[:,1]*ss)/parent['radii'][0];v=(-xy[:,0]*ss+xy[:,1]*co)/parent['radii'][1];self.assertLess(float(np.sqrt(u*u+v*v).min()),.15)
                for child in children:
                    ratio=(child['radii'][0]*child['radii'][1]/area)**.5;self.assertLess(ratio,1);self.assertAlmostEqual(child['height']/parent['height'],ratio,delta=1e-12)
                    for key in ['role','phases','denominators','tilt']:self.assertEqual(child[key],parent[key])
        self.assertEqual(new,[row for f in families for row in f['children']]);radius=lambda rows:np.sqrt([x['radii'][0]*x['radii'][1] for x in rows]);self.assertLess(float(np.median(radius(new))),float(np.median(radius(old)))*.8)

    def test_actual_indexed_frames_for_both_material_primitives(self):
        _,b,c=pair();total=0
        for p in b.doc['meshes'][0]['primitives']:
            ids=np.asarray(b.accessor(p['indices'])[1]).reshape(-1,3);total+=len(ids);pos=attr(b,'POSITION')[ids].astype(float);n=attr(b,'NORMAL')[ids].astype(float);t=attr(b,'TANGENT')[ids].astype(float);uv=np.asarray(b.accessor(p['attributes']['TEXCOORD_0'])[1])[ids].astype(float);e1=pos[:,1]-pos[:,0];e2=pos[:,2]-pos[:,0];face=np.cross(e1,e2);self.assertTrue(np.all(face[:,2]>0));self.assertTrue(np.all(np.sum(face[:,None,:]*n,axis=2)>0));self.assertLess(float(abs(np.linalg.norm(n,axis=2)-1).max()),2e-6);self.assertLess(float(abs(np.linalg.norm(t[:,:,:3],axis=2)-1).max()),2e-6);self.assertLess(float(abs(np.sum(n*t[:,:,:3],axis=2)).max()),2e-6)
            d1=uv[:,1]-uv[:,0];d2=uv[:,2]-uv[:,0];det=d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0];self.assertTrue(np.all(det>0));gt=(e1*d2[:,1,None]-e2*d1[:,1,None])/det[:,None];gb=(e2*d1[:,0,None]-e1*d2[:,0,None])/det[:,None];proj=gt[:,None,:]-n*np.sum(n*gt[:,None,:],axis=2)[:,:,None];proj/=np.linalg.norm(proj,axis=2)[:,:,None];self.assertGreater(float(np.sum(proj*t[:,:,:3],axis=2).min()),.99999);self.assertTrue(np.all(np.sum(np.cross(n,t[:,:,:3])*gb[:,None,:],axis=2)*t[:,:,3]>0))
        self.assertEqual(total,368000);self.assertEqual(b.stats['degenerate_triangles'],0)

    def test_frozen_sources_and_actual_model_hash(self):
        c=json.loads((OUT/'claim.json').read_text())
        for p,v in c['frozen_inputs'].items():self.assertEqual(sha(p),v,p)
        m=json.loads((OUT/'sample/manifest.json').read_text());self.assertEqual(sha(m['path']),m['sha256']);self.assertEqual(sha(Path(__file__).with_name('build_hierarchy140.py')),m['generator_sha256'])

    def test_actual_import_preserves_camera_lighting_and_fine_material(self):
        c=json.loads((OUT/'claim.json').read_text());old=json.loads(Path(c['source_delivery']).read_text())['capture'];new=json.loads((OUT/'capture-after/manifest.json').read_text());self.assertEqual(new['scene'],old['scene']);self.assertEqual(sha(new['model']),new['model_sha256']);self.assertEqual(sha(new['render']),new['render_sha256']);self.assertEqual(sha(Path(__file__).with_name('render_hierarchy140.py')),new['adapter_sha256']);probe=json.loads((OUT/'capture-after/probes140.json').read_text());self.assertEqual(probe['fine_polygons'],51200);self.assertEqual(probe['coarse_polygons'],316800);self.assertEqual(probe['fine_image'],'local134_composed_polarity122_angular_grain');self.assertEqual(probe['fine_UV'],'UVMap.003');self.assertAlmostEqual(probe['fine_strength'],1.65,delta=1e-6)
        with Image.open(new['render']) as im:im.load();self.assertEqual(im.size,(800,800))


if __name__=='__main__':
    names=['test_size_hierarchy_changes_relief_without_extra_topology'] if RED else [n for n in unittest.defaultTestLoader.getTestCaseNames(Hierarchy140) if not ('--resources' in sys.argv and 'actual_import' in n)]
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(Hierarchy140(n) for n in names)).wasSuccessful())
