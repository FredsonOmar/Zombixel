"""134 normal-atlas resource QA; shading controls do not establish realism."""
from pathlib import Path
from functools import lru_cache
import copy,hashlib,io,json,runpy,sys,unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment134'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();RED='--baseline' in sys.argv
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:h=runpy.run_path(str(Path(__file__).with_name('test_panel96.py')))['h']
finally:sys.argv=saved
rd=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')))['read']


def attr(a,p,k):return np.asarray(a.accessor(p['attributes'][k])[1])


@lru_cache(None)
def pair():
    c=json.loads((OUT/'claim.json').read_text());a=h.Audit(Path(c['source_model']));result=a.run();assert not result['errors'],result['errors'];b=a if RED else h.Audit(OUT/'sample/candidate134.glb')
    if not RED:result=b.run();assert not result['errors'],result['errors']
    return a,b,c


def image_bytes(a,i):return bytes(a.view(a.doc['images'][i]['bufferView'])[0])


class Grain134(unittest.TestCase):
    def test_dedicated_local_normal_image_contract(self):
        _,b,c=pair();self.assertEqual(len(b.doc['images']),c['predeclared_QA']['new_image_count']);self.assertEqual(len(b.doc['materials']),2)

    def test_all_geometry_prior_materials_images_and_uv_exact(self):
        a,b,c=pair();old=a.doc['meshes'][0]['primitives'][0];new=b.doc['meshes'][0]['primitives'];self.assertEqual(len(new),2);self.assertEqual(new[0]['material'],0);self.assertEqual(new[1]['material'],1)
        self.assertEqual(b.doc['materials'][0],a.doc['materials'][0]);oldids=np.asarray(a.accessor(old['indices'])[1]);newids=np.concatenate([b.accessor(p['indices'])[1] for p in new]);self.assertTrue(np.array_equal(oldids,newids))
        for p in new:
            for k in old['attributes']:self.assertTrue(np.array_equal(attr(a,old,k),attr(b,p,k)),k)
        for i in range(3):self.assertEqual(image_bytes(a,i),image_bytes(b,i))
        olddoc,oldbin=rd(c['source_model']);newdoc,newbin=rd(OUT/'sample/candidate134.glb');self.assertEqual(newbin[:len(oldbin)],oldbin)
        norm=copy.deepcopy(newdoc);norm['meshes'][0]['primitives']=olddoc['meshes'][0]['primitives'];norm['materials']=norm['materials'][:-1];norm['images']=norm['images'][:-1];norm['textures']=norm['textures'][:-1];norm['samplers']=norm['samplers'][:-1];norm['accessors']=norm['accessors'][:-3];norm['bufferViews']=norm['bufferViews'][:-2];norm['buffers']=olddoc['buffers'];self.assertEqual(norm,olddoc)
        mat=copy.deepcopy(newdoc['materials'][1]);self.assertEqual(mat.pop('name'),'first_window_granules134_plaster');mat.pop('extras');mat['normalTexture']=olddoc['materials'][0]['normalTexture'];expected=copy.deepcopy(olddoc['materials'][0]);expected.pop('name');expected.pop('extras');self.assertEqual(mat,expected)

    def test_only_fine_primitive_consumes_uv3_and_same_positive_tangent_frame(self):
        _,b,c=pair();coarse,fine=b.doc['meshes'][0]['primitives'];self.assertNotIn('TEXCOORD_3',coarse['attributes']);self.assertEqual(b.doc['accessors'][coarse['indices']]['count']//3,316800);self.assertEqual(b.doc['accessors'][fine['indices']]['count']//3,51200)
        m=b.doc['materials'][1];self.assertEqual(m['normalTexture'],{'index':3,'texCoord':3,'scale':1.65});self.assertEqual(b.doc['textures'][3]['source'],3)
        ids=np.asarray(b.accessor(fine['indices'])[1]).reshape(-1);pos=attr(b,fine,'POSITION')[ids].astype(float);uv=attr(b,fine,'TEXCOORD_3')[ids].astype(float);x0,x1,y0,y1=c['atlas_bounds'];expected=np.column_stack(((pos[:,0]-x0)/(x1-x0),(pos[:,1]-y0)/(y1-y0)));self.assertLess(float(abs(uv-expected).max()),1e-7)
        tri=uv.reshape(-1,3,2);u=tri[:,1]-tri[:,0];v=tri[:,2]-tri[:,0];self.assertTrue(np.all(u[:,0]*v[:,1]-u[:,1]*v[:,0]>0))
        xyz=pos.reshape(-1,3,3);e1=xyz[:,1]-xyz[:,0];e2=xyz[:,2]-xyz[:,0];det=u[:,0]*v[:,1]-u[:,1]*v[:,0];gt=(e1*v[:,1,None]-e2*u[:,1,None])/det[:,None];n=attr(b,fine,'NORMAL')[ids].reshape(-1,3,3).astype(float);t=attr(b,fine,'TANGENT')[ids].reshape(-1,3,4).astype(float);proj=gt[:,None,:]-n*np.sum(n*gt[:,None,:],axis=2)[:,:,None];proj/=np.linalg.norm(proj,axis=2)[:,:,None];self.assertGreater(float(np.sum(proj*t[:,:,:3],axis=2).min()),.99999)

    def test_decoded_authored_normal_finitude_polarity_and_high_face_coverage(self):
        a,b,c=pair();m=json.loads((OUT/'sample/manifest.json').read_text());field=np.load(m['height_field'],allow_pickle=False).astype(float);self.assertEqual(field.shape,(512,512));self.assertTrue(np.isfinite(field).all());self.assertLess(float(abs(field).max()),c['predeclared_QA']['height_max_abs'])
        with Image.open(io.BytesIO(image_bytes(b,3))) as im:im.load();self.assertEqual(im.size,(512,512));pixels=np.asarray(im.convert('RGB'))
        self.assertEqual(image_bytes(b,3),Path(m['normal_png']).read_bytes());normal=pixels/127.5-1;self.assertTrue(np.isfinite(normal).all());self.assertTrue(np.all(normal[:,:,2]>0));self.assertLess(float(abs(np.linalg.norm(normal,axis=2)-1).max()),.012)
        # Independent old-normal sampler in scalar-axis coordinates, then slope comparison.
        with Image.open(io.BytesIO(image_bytes(a,2))) as im:im.load();oldpixels=np.asarray(im.convert('RGB'),dtype=float)/127.5-1
        x0,x1,y0,y1=c['atlas_bounds'];n=512;xs=x0+(np.arange(n)+.5)*(x1-x0)/n;ys=y0+(np.arange(n)+.5)*(y1-y0)/n;X,Y=np.meshgrid(xs,ys);H,W=oldpixels.shape[:2];sx=(X*.5%1)*W-.5;sy=(Y*.5%1)*H-.5;ix=np.floor(sx).astype(int);iy=np.floor(sy).astype(int);fx=sx-ix;fy=sy-iy;old=np.zeros((512,512,3))
        for dy,wy in [(0,1-fy),(1,fy)]:
            for dx,wx in [(0,1-fx),(1,fx)]:old+=oldpixels[(iy+dy)%H,(ix+dx)%W]*(wy*wx)[:,:,None]
        old_slope=old[:,:,:2]/old[:,:,2,None];dx=(field[:,2:]-field[:,:-2])/(2*(x1-x0)/n);dy=(field[2:]-field[:-2])/(2*(y1-y0)/n);slope=old_slope[1:-1,1:-1].copy();slope[:,:,0]-=dx[1:-1];slope[:,:,1]+=dy[:,1:-1];expected=np.dstack((slope,np.ones(slope.shape[:2])));expected/=np.linalg.norm(expected,axis=2)[:,:,None];self.assertLess(float(abs(expected-normal[1:-1,1:-1]).max()),.0041)
        fine=b.doc['meshes'][0]['primitives'][1];ids=np.asarray(b.accessor(fine['indices'])[1]).reshape(-1);pos=attr(b,fine,'POSITION')[ids];uv=attr(b,fine,'TEXCOORD_3')[ids];column=np.clip((uv[:,0]*512).astype(int),0,511);row=np.clip((uv[:,1]*512).astype(int),0,511);difference=np.linalg.norm(normal-old/np.linalg.norm(old,axis=2)[:,:,None],axis=2);high=pos[:,2]>4.503;fraction=float(np.mean(difference[row[high],column[high]]>.025));self.assertGreater(fraction,c['predeclared_QA']['high_cap_normal_change_fraction_min'])

    def test_new_reference_and_frozen_sources_and_actual_output(self):
        c=json.loads((OUT/'claim.json').read_text())
        for p,v in c['frozen_inputs'].items():self.assertEqual(sha(p),v,p)
        with Image.open(c['reference']) as im:im.load();self.assertEqual(im.size,(1774,887))
        m=json.loads((OUT/'sample/manifest.json').read_text());self.assertEqual(sha(m['path']),m['sha256']);self.assertEqual(sha(Path(__file__).with_name('build_grain134.py')),m['generator_sha256'])
        for key in ('normal_png','height_field','grain_records'):self.assertEqual(sha(m[key]),m[key+'_sha256'])

    def test_actual_reimport_binds_new_map_uv3_and_old_map_outside(self):
        c=json.loads((OUT/'claim.json').read_text());old=json.loads(Path(c['source_delivery']).read_text())['capture'];new=json.loads((OUT/'capture-after/manifest.json').read_text());self.assertEqual(new['scene'],old['scene']);self.assertEqual(sha(new['model']),new['model_sha256']);self.assertEqual(sha(new['render']),new['render_sha256']);self.assertEqual(sha(Path(__file__).with_name('render_grain134.py')),new['adapter_sha256'])
        probe=json.loads((OUT/'capture-after/material-probes134.json').read_text());self.assertEqual(probe['new_image_dimensions'],[512,512]);self.assertEqual(probe['color_space'],'Non-Color');self.assertEqual(probe['normal_strength'],probe['old_normal_strength']);self.assertAlmostEqual(probe['normal_strength'],1.65,delta=1e-6);self.assertEqual(probe['fine_polygons'],51200);self.assertEqual(probe['coarse_polygons'],316800);self.assertEqual(probe['UV_map_used'],'TEXCOORD_3')


if __name__=='__main__':
    names=['test_dedicated_local_normal_image_contract'] if RED else [n for n in unittest.defaultTestLoader.getTestCaseNames(Grain134) if not ('--resources' in sys.argv and 'actual_reimport' in n)]
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(Grain134(n) for n in names)).wasSuccessful())
