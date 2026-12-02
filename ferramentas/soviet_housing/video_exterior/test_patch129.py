"""129 offline compound-profile QA; resource GREEN is not appearance approval."""
from pathlib import Path
import copy,hashlib,json,runpy,sys,unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment129'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();RED='--baseline' in sys.argv
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:helpers=runpy.run_path(str(Path(__file__).with_name('test_panel96.py')))
finally:sys.argv=saved
h=helpers['h'];rd=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')))['read']


def load(path):
    a=h.Audit(Path(path));result=a.run();assert not result['errors'],result['errors'];return a


def attr(a,key):
    p=a.doc['meshes'][0]['primitives'][0];return np.asarray(a.accessor(p['attributes'][key])[1],dtype=float)


def pair():
    c=json.loads((OUT/'claim.json').read_text());old=load(c['source_model'])
    new=old if RED else load(OUT/'sample/candidate129.glb');return old,new,c


class Patch129(unittest.TestCase):
    def test_compound_projection_changes_macroheight_without_lowering_background(self):
        a,b,c=pair();old=attr(a,'POSITION');new=attr(b,'POSITION');delta=new[:,2]-old[:,2];q=c['predeclared_QA']
        self.assertGreater(float(delta.max()),q['min_delta_z_max'])
        self.assertGreaterEqual(float(delta.min()),-q['delta_nonnegative_tolerance'])
        self.assertLessEqual(float(delta.max()),q['max_delta_z'])
        self.assertGreater(float(np.mean(delta>.002)),q['min_fraction_delta_over_0_002'])
        self.assertLess(float(np.mean(delta>1e-6)),q['max_fraction_changed'])
        self.assertGreater(float(np.mean(delta==0)),q['min_fraction_unchanged'])
        self.assertGreater(int(np.sum(new[:,2]>4.510)),q['min_corners_above4_510'])
        xy,index,inverse=np.unique(old[:,:2],axis=0,return_index=True,return_inverse=True)
        self.assertTrue(np.array_equal(delta,delta[index][inverse]))
        if not RED:
            m=json.loads((OUT/'sample/manifest.json').read_text());groups=m['compound_cluster_records']
            self.assertEqual(len(groups),q['nominal_groups'])
            for row in groups:self.assertTrue(q['lobes_per_group'][0]<=len(row['lobes'])<=q['lobes_per_group'][1])

    def test_only_allowed_attributes_and_appended_buffers_change(self):
        c=json.loads((OUT/'claim.json').read_text());old,ob=rd(c['source_model']);new,nb=rd(OUT/'sample/candidate129.glb')
        norm=copy.deepcopy(new);op=old['meshes'][0]['primitives'][0];np_=norm['meshes'][0]['primitives'][0]
        for key in ('POSITION','NORMAL','TANGENT'):np_['attributes'][key]=op['attributes'][key]
        self.assertEqual(len(new['accessors']),len(old['accessors'])+3);self.assertEqual(len(new['bufferViews']),len(old['bufferViews'])+3)
        norm['accessors']=norm['accessors'][:-3];norm['bufferViews']=norm['bufferViews'][:-3];norm['buffers']=old['buffers']
        self.assertEqual(norm,old);self.assertEqual(nb[:len(ob)],ob)
        a,b,_=pair();self.assertTrue(np.array_equal(attr(a,'POSITION')[:,:2],attr(b,'POSITION')[:,:2]))
        for key in ('TEXCOORD_0','TEXCOORD_1','TEXCOORD_2'):self.assertTrue(np.array_equal(attr(a,key),attr(b,key)))

    def test_actual_frames_and_winding_on_unchanged_grid(self):
        _,a,_=pair();p=a.doc['meshes'][0]['primitives'][0];pos=attr(a,'POSITION');n=attr(a,'NORMAL');t=attr(a,'TANGENT');uv=attr(a,'TEXCOORD_0');ids=np.asarray(a.accessor(p['indices'])[1]).reshape(-1,3);tri=pos[ids]
        self.assertEqual(len(ids),320000);self.assertEqual(a.stats['degenerate_triangles'],0)
        self.assertLess(float(abs(np.linalg.norm(n,axis=1)-1).max()),2e-6);self.assertLess(float(abs(np.linalg.norm(t[:,:3],axis=1)-1).max()),2e-6);self.assertLess(float(abs(np.sum(n*t[:,:3],axis=1)).max()),2e-6)
        e1=tri[:,1]-tri[:,0];e2=tri[:,2]-tri[:,0];face=np.cross(e1,e2);self.assertTrue(np.all(face[:,2]>0));self.assertTrue(np.all(np.sum(face[:,None,:]*n[ids],axis=2)>0))
        d1=uv[ids[:,1]]-uv[ids[:,0]];d2=uv[ids[:,2]]-uv[ids[:,0]];det=d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0];self.assertTrue(np.all(det>0))
        gt=(e1*d2[:,1,None]-e2*d1[:,1,None])/det[:,None];gb=(e2*d1[:,0,None]-e1*d2[:,0,None])/det[:,None]
        proj=gt[:,None,:]-n[ids]*np.sum(n[ids]*gt[:,None,:],axis=2)[:,:,None];proj/=np.linalg.norm(proj,axis=2)[:,:,None]
        self.assertGreater(float(np.sum(proj*t[ids,:3],axis=2).min()),.99999);self.assertTrue(np.all(np.sum(np.cross(n[ids],t[ids,:3])*gb[:,None,:],axis=2)*t[ids,3]>0))
        self.assertGreater(float(pos[:,2].min()),4.499);self.assertLess(float(pos[:,2].max()),4.522)

    def test_peak_truncation_preserves_placements_and_only_lowers_first_trial(self):
        first=json.loads((OUT/'initial-pointed-clusters/sample/manifest.json').read_text())
        final=json.loads((OUT/'sample/manifest.json').read_text())
        clean=copy.deepcopy(final['compound_cluster_records'])
        for group in clean:
            for lobe in group['lobes']:self.assertEqual(len(lobe.pop('inclined_caps')),2)
        self.assertEqual(clean,first['compound_cluster_records'])
        before=load(OUT/'initial-pointed-clusters/sample/candidate129.glb');_,after,_=pair()
        delta=attr(after,'POSITION')[:,2]-attr(before,'POSITION')[:,2]
        self.assertLess(float(delta.min()),-.001);self.assertLessEqual(float(delta.max()),5e-7)

    def test_frozen_sources_models_and_STOP(self):
        c=json.loads((OUT/'claim.json').read_text())
        for path,digest in c['frozen_inputs'].items():self.assertEqual(sha(path),digest,path)
        d=json.loads(Path(c['source_delivery']).read_text());v=json.loads(Path(d['preservation']['variation120']).read_text())
        for row in v['models_preserved']:self.assertEqual(sha(row['path']),row['sha256'])
        m=json.loads((OUT/'sample/manifest.json').read_text());self.assertEqual(sha(m['path']),m['sha256']);self.assertEqual(sha(Path(__file__).with_name('build_patch129.py')),m['generator_sha256'])

    def test_reimport_render_same_presentation_and_normal_binding(self):
        c=json.loads((OUT/'claim.json').read_text());d=json.loads(Path(c['source_delivery']).read_text());old=next(x['record'] for x in d['captures'] if x['record']['case']=='candidate127')
        new=json.loads((OUT/'capture-candidate129/manifest.json').read_text());self.assertEqual(old['scene'],new['scene'])
        self.assertEqual(old['normal_strength'],new['normal_strength']);self.assertEqual(old['normal_image'],new['normal_image'])
        self.assertEqual(sha(new['model']),new['model_sha256']);self.assertEqual(sha(new['render']),new['render_sha256']);self.assertEqual(sha(Path(__file__).with_name('render_patch129.py')),new['adapter_sha256'])
        with Image.open(new['render']) as im:im.load();self.assertEqual(im.size,(1000,1000));self.assertGreater(float(np.asarray(im).std()),10)


if __name__=='__main__':
    names=['test_compound_projection_changes_macroheight_without_lowering_background'] if RED else [n for n in unittest.defaultTestLoader.getTestCaseNames(Patch129) if not ('--resources' in sys.argv and 'reimport_render' in n)]
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(Patch129(n) for n in names)).wasSuccessful())
