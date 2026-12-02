"""126 coarse geometry independent resource/preservation checks for an open continuous overlay.
Not a closed-solid/collision certificate or gameplay test.
"""
from pathlib import Path
import copy,hashlib,json,runpy,sys,unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment126';RED='--baseline' in sys.argv
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:g=runpy.run_path(str(Path(__file__).with_name('test_panel96.py')))
finally:sys.argv=saved
h=g['h'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def arr(a,p,key):return np.asarray(a.accessor(p['attributes'][key])[1],dtype=float)
def binary(p):
    b=p.read_bytes();n=int.from_bytes(b[12:16],'little');return b[28+n:]


class CoarsePlaster126(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=json.loads((OUT/'claim.json').read_text());cls.items=[]
        for row in cls.c['source_models']:
            old=h.Audit(Path(row['path']));new=h.Audit(Path(row['path']) if RED else OUT/'candidate'/row['case']/Path(row['path']).name)
            for a in (old,new):assert not a.run()['errors']
            cls.items.append((row,old,new))

    def test_larger_physical_relief_on_identical_grid_not_only_normal_change(self):
        for row,old,new in self.items:
            p=new.doc['meshes'][138]['primitives'][0];op=old.doc['meshes'][138]['primitives'][0];pos=arr(new,p,'POSITION');before=arr(old,op,'POSITION');self.assertTrue(np.array_equal(pos[:,:2],before[:,:2]));self.assertGreater(float(pos[:,2].max()-4.5),float(before[:,2].max()-4.5)*1.5);self.assertGreater(float(np.mean(np.abs(pos[:,2]-before[:,2])>.0005)),.10);self.assertEqual(new.stats['triangles'],old.stats['triangles']);self.assertEqual(new.doc['materials'],old.doc['materials']);self.assertEqual(p['indices'],op['indices']);self.assertEqual(p['attributes']['TEXCOORD_0'],op['attributes']['TEXCOORD_0'])

    def test_all_old_base_material_images_UVs_topology_preserved_except_three_attributes(self):
        for row,old,new in self.items:
            norm=copy.deepcopy(new.doc);norm['nodes'][0]['extras'].pop('environment126');p=norm['meshes'][138]['primitives'][0]
            for key in ('POSITION','NORMAL','TANGENT'):p['attributes'][key]=old.doc['meshes'][138]['primitives'][0]['attributes'][key]
            norm['accessors']=norm['accessors'][:-3];norm['bufferViews']=norm['bufferViews'][:-3];norm['buffers']=copy.deepcopy(old.doc['buffers']);self.assertEqual(norm,old.doc);self.assertEqual(binary(new.path)[:len(binary(old.path))],binary(old.path));self.assertEqual(new.stats['degenerate_triangles'],0)

    def test_continuous_height_support_normals_tangents_and_shared_coordinate_welds(self):
        for row,old,new in self.items:
            p=new.doc['meshes'][138]['primitives'][0];pos=arr(new,p,'POSITION');n=arr(new,p,'NORMAL');t=arr(new,p,'TANGENT');uv=arr(new,p,'TEXCOORD_0');uv2=arr(new,p,'TEXCOORD_2');ids=np.asarray(new.accessor(p['indices'])[1]).reshape(-1,3);tri=pos[ids];self.assertGreater(len(tri),100000);self.assertGreater(float(pos[:,2].max()),4.503);self.assertGreaterEqual(float(pos[:,2].min()),4.49979);self.assertLessEqual(float(pos[:,2].max()),4.517);self.assertTrue(np.allclose(uv,pos[:,:2]*.5,atol=3e-7,rtol=0));self.assertTrue(np.allclose(uv2[:,0],(pos[:,0]-6)/3,atol=3e-7,rtol=0));self.assertTrue(np.allclose(uv2[:,1],(5.95-pos[:,1])/2.7,atol=3e-7,rtol=0));self.assertLess(float(np.abs(np.linalg.norm(n,axis=1)-1).max()),2e-6);self.assertLess(float(np.abs(np.linalg.norm(t[:,:3],axis=1)-1).max()),2e-6);self.assertLess(float(np.abs(np.sum(n*t[:,:3],axis=1)).max()),2e-6)
            e1=tri[:,1]-tri[:,0];e2=tri[:,2]-tri[:,0];face=np.cross(e1,e2);self.assertTrue(np.all(face[:,2]>0));self.assertGreater(float(np.sum(face[:,None,:]*n[ids],axis=2).min()),0);du=uv[ids[:,1]]-uv[ids[:,0]];dv=uv[ids[:,2]]-uv[ids[:,0]];det=du[:,0]*dv[:,1]-du[:,1]*dv[:,0];self.assertTrue(np.all(det>0));gt=(e1*dv[:,1,None]-e2*du[:,1,None])/det[:,None];gb=(e2*du[:,0,None]-e1*dv[:,0,None])/det[:,None];proj=gt[:,None,:]-n[ids]*np.sum(n[ids]*gt[:,None,:],axis=2)[:,:,None];proj/=np.linalg.norm(proj,axis=2)[:,:,None];self.assertGreater(float(np.sum(proj*t[ids,:3],axis=2).min()),.99999);self.assertTrue(np.all(np.sum(np.cross(n[ids],t[ids,:3])*gb[:,None,:],axis=2)*t[ids,3]>0))
            # Identical XY coordinates must have identical Z: no detached islands/steps.
            keys=np.ascontiguousarray(pos[:,:2]).view(np.dtype((np.void,pos[:,:2].dtype.itemsize*2))).ravel();order=np.argsort(keys);same=keys[order][1:]==keys[order][:-1];self.assertTrue(np.all(pos[order][1:,2][same]==pos[order][:-1,2][same]));self.assertGreater(int(same.sum()),len(pos)//2)
            # Finite independent triangle-union support checks, both vertices and centers.
            oldp=old.doc['meshes'][1]['primitives'][1];sp=arr(old,oldp,'POSITION');sn=arr(old,oldp,'NORMAL');si=np.asarray(old.accessor(oldp['indices'])[1]).reshape(-1,3);mask=(sn[si][...,2]>.999999).all(axis=1)&(np.abs(sp[si][...,2]-4.5)<1e-6).all(axis=1);support=sp[si[mask],:2];a=support[:,0];b=support[:,1]-a;c=support[:,2]-a;den=b[:,0]*c[:,1]-b[:,1]*c[:,0];points=np.concatenate((pos[::max(1,len(pos)//4096),:2],tri[::max(1,len(tri)//4096),:,:2].mean(axis=1)))
            for start in range(0,len(points),512):
                d=points[start:start+512,None,:]-a;u=(d[:,:,0]*c[:,1]-d[:,:,1]*c[:,0])/den;v=(b[:,0]*d[:,:,1]-b[:,1]*d[:,:,0])/den;self.assertTrue(np.all(((u>=-1e-6)&(v>=-1e-6)&(u+v<=1+1e-6)).any(axis=1)))

    def test_preservation_sources_120_115_canonicals_STOP(self):
        c=self.c
        for key in ('source_delivery','accepted_variation','accepted_sill','reference'):self.assertEqual(sha(c[key]),c[key+'_sha256'])
        for p,v in json.loads(Path(c['source_delivery']).read_text())['sources'].items():self.assertEqual(sha(p),v)
        for p,v in c['recipe_dependencies'].items():self.assertEqual(sha(p),v)
        for key in ('accepted_variation','accepted_sill'):
            for m in json.loads(Path(c[key]).read_text())['models_preserved']:self.assertEqual(sha(m['path']),m['sha256'])
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),c['STOP_sha256']);can=json.loads((ROOT/'output/soviet-housing-video-exterior/review-64/final-review-64.json').read_text())
        for p,v in can['protected_models'].items():self.assertEqual(sha(p),v)
        for m in can['records']:self.assertEqual(sha(m['model']),m['model_sha256'])

    def test_reimported_captures_same_camera_light_and_actual_continuous_overlay(self):
        for view in ('grain','general'):
            p=OUT/('capture-'+view)/'after/manifest.json';m=json.loads(p.read_text());control=json.loads(Path(m['control_manifest']).read_text());self.assertEqual(sha(m['record']['model']),m['record']['model_sha256']);self.assertEqual(sha(Path(__file__).with_name('render_grain126.py')),m['adapter_sha256']);self.assertEqual(sha(m['expanded_core']),m['expanded_core_sha256']);self.assertEqual(sha(m['control_manifest']),m['control_manifest_sha256']);source=Path(m['expanded_core']).read_text().replace('OUT = Path(%r)'%str(p.parent),'OUT = Path(%r)'%str(Path(control['expanded_core']).parent),1).replace("path = Path(%r) / ('bloco_baixo_' + variant + '.glb')"%str(Path(m['record']['model']).parent),"path = Path(%r) / ('bloco_baixo_' + variant + '.glb')"%str(Path(control['record']['model']).parent),1);self.assertEqual(source,Path(control['expanded_core']).read_text());self.assertAlmostEqual(m['effective_imported_normal_strength'][0]['normal_strength'],1.65,delta=1e-6)
            for row in m['record']['renders']:
                self.assertEqual(sha(row['path']),row['sha256'])
                with Image.open(row['path']) as im:im.load();self.assertEqual(im.size,(1200,900))


if __name__=='__main__':
    names=['test_larger_physical_relief_on_identical_grid_not_only_normal_change'] if RED else [n for n in unittest.defaultTestLoader.getTestCaseNames(CoarsePlaster126) if not ('--resources' in sys.argv and 'reimported_captures' in n)];sys.exit(not unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(CoarsePlaster126(n) for n in names)).wasSuccessful())
