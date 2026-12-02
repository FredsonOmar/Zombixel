"""113 independent right-end specification, exterior shell and approved-window locks."""
from pathlib import Path
from collections import Counter
from unittest.mock import patch
import copy,hashlib,json,runpy,sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment113';RED='--baseline' in sys.argv
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:g=runpy.run_path(str(Path(__file__).with_name('test_panel96.py')))
finally:sys.argv=saved
h=g['h'];ids=g['ids'];arr=g['arr'];tri=g['tri'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
ANGLES=np.linspace(0,np.pi/2,7);ARC=np.stack((4.046+.006*np.cos(ANGLES),4.654+.006*np.sin(ANGLES)),axis=1);SECTION=np.vstack(([(4.005,4.17),(4.075,4.17),(4.052,4.632)],ARC,[(4.015,4.66),(4.005,4.642)]));LEFT=[(6.868-.018*np.cos(a),.018-.018*np.sin(a),0) for a in ANGLES];STATIONS=LEFT+[(8.125,0,0),(8.125,0,1)]+[(15-x,d,1) for x,d,_ in LEFT[::-1]]
EXPECTED=set()
for x,d,k in STATIONS:
    for y,z in SECTION:
        depth=z-d*min(1,max(0,(z-4.632)/.028));weight=min(1,max(0,(depth-4.50)/.08))*k
        EXPECTED.add(tuple(float(np.float32(v)) for v in (x+.012*weight,y+.0045*(y-4.0335)/.0185*weight,depth+.004*min(1,max(0,(depth-4.632)/.028))*k)))


def binary(p):
    b=p.read_bytes();n=int.from_bytes(b[12:16],'little');return b[28+n:]


def records(a,p,mask):
    ii=ids(a,p);v=np.concatenate([arr(a,p,k)[ii].reshape(len(ii),-1) for k in sorted(p['attributes'])],axis=1);return Counter(tuple(x) for x in v[mask])


class WhiteEnd113(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=json.loads((OUT/'claim.json').read_text());cls.items=[]
        for row in cls.c['source_models']:
            old=h.Audit(Path(row['path']));new=h.Audit(Path(row['path']) if RED else OUT/'candidate'/row['case']/Path(row['path']).name)
            for a in (old,new):assert not a.run()['errors']
            cls.items.append((old,new))

    def test_right_white_shoulder_nominal_closed_shell_and_outward_normals(self):
        for old,new in self.items:
            p=new.doc['meshes'][136]['primitives'][0];t=tri(new,p);self.assertEqual(t.shape,(376,3,3));self.assertEqual(set(map(tuple,t.reshape(-1,3))),EXPECTED);self.assertEqual(new.doc['materials'][p['material']]['name'],'primary_window_white_frames');edges=Counter((tuple(a),tuple(b)) for f in t for a,b in zip(f,np.roll(f,-1,axis=0)));self.assertTrue(all(v==1 and edges[(b,a)]==1 for (a,b),v in edges.items()));cross=np.cross(t[:,1].astype(float)-t[:,0],t[:,2].astype(float)-t[:,0]);n=arr(new,p,'NORMAL')[ids(new,p)];self.assertTrue((np.einsum('ij,ikj->ik',cross,n)>0).all());self.assertTrue(np.allclose(n,cross[:,None,:]/np.linalg.norm(cross,axis=1)[:,None,None],rtol=0,atol=2e-7));v=t.astype(float);vol=np.einsum('ij,ij->i',v[:,0],np.cross(v[:,1],v[:,2])).sum()/6;self.assertGreater(vol,.036);self.assertLess(vol,.038);self.assertAlmostEqual(float(t[:,:,0].max()),8.162,delta=5e-7);self.assertAlmostEqual(float(t[:,:,2].max()),4.664,delta=5e-7)

    def test_left_old_corner_attributes_rear_and_center_unchanged_with_visible_shoulder(self):
        for old,new in self.items:
            p=old.doc['meshes'][136]['primitives'][0];q=new.doc['meshes'][136]['primitives'][0];a=tri(old,p);b=tri(new,q);self.assertEqual(records(old,p,(a[:,:,0]<6.87).all(axis=1)),records(new,q,(b[:,:,0]<6.87).all(axis=1)));self.assertEqual({tuple(v) for v in a.reshape(-1,3) if v[2]==np.float32(4.17)},{tuple(v) for v in b.reshape(-1,3) if v[2]==np.float32(4.17) and v[0]!=np.float32(8.125)})
            for x in (6.90,7.5,8.10):
                for y in (4.025,4.04):
                    oldhit=h.ray((x,y,5),(0,0,-1),a.tolist());newhit=h.ray((x,y,5),(0,0,-1),b.tolist());self.assertTrue(oldhit and newhit);self.assertAlmostEqual(oldhit[0],newhit[0],delta=5e-7)
            shoulder=h.ray((8.14,4.054,5),(0,0,-1),b.tolist());prior=h.ray((8.14,4.054,5),(0,0,-1),a.tolist());self.assertTrue(shoulder and prior);self.assertLess(5-prior[0],4.632);self.assertGreater(5-shoulder[0],4.64)
            moved=b.copy();moved[moved[:,:,0]>8.125,0]-=.02;self.assertNotEqual(set(map(tuple,moved.reshape(-1,3))),EXPECTED)

    def test_every_other_primitive_resource_and_approved_leaf_graypiece_exclusion_exact(self):
        for old,new in self.items:
            self.assertEqual(len(new.doc['meshes']),len(old.doc['meshes']));self.assertEqual(len(new.doc['meshes'][136]['primitives']),1)
            for mi,m in enumerate(old.doc['meshes']):
                if mi!=136:self.assertEqual(m,new.doc['meshes'][mi])
            norm=copy.deepcopy(new.doc);norm['meshes'][136]=copy.deepcopy(old.doc['meshes'][136]);norm['nodes'][0]['extras'].pop('environment113')
            for k in ('accessors','bufferViews','buffers'):norm[k]=copy.deepcopy(old.doc[k])
            self.assertEqual(norm,old.doc);self.assertEqual(new.doc['accessors'][:len(old.doc['accessors'])],old.doc['accessors']);self.assertEqual(new.doc['bufferViews'][:len(old.doc['bufferViews'])],old.doc['bufferViews']);self.assertEqual(binary(new.path)[:len(binary(old.path))],binary(old.path));self.assertEqual(new.stats['triangles'],old.stats['triangles']+44);self.assertEqual(new.stats['degenerate_triangles'],0);self.assertTrue(h.audit_tangent_basis(new)['passed'])
            for im in old.doc['images']:self.assertEqual(bytes(new.view(im['bufferView'])[0]),bytes(old.view(im['bufferView'])[0]))

    def test_dependency_guard_and_sources_approval_canonical14_stop_locked(self):
        c=self.c
        for k in ('source_delivery','accepted_window','reference','reference_scope_clarification'):self.assertEqual(sha(c[k]),c[k+'_sha256'])
        for row in c['source_models']:self.assertEqual(sha(row['path']),row['sha256'])
        for p,v in json.loads(Path(c['source_delivery']).read_text())['sources'].items():self.assertEqual(sha(p),v)
        for p,v in c['recipe_dependencies'].items():self.assertEqual(sha(p),v)
        for row in json.loads(Path(c['accepted_window']).read_text())['models']:self.assertEqual(sha(row['path']),row['sha256'])
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),c['STOP_sha256']);can=json.loads((ROOT/'output/soviet-housing-video-exterior/review-64/final-review-64.json').read_text());self.assertEqual(len(can['protected_models']),14)
        for p,v in can['protected_models'].items():self.assertEqual(sha(p),v)
        for row in can['records']:self.assertEqual(sha(row['model']),row['model_sha256'])
        mod=runpy.run_path(str(Path(__file__).with_name('build_environment113.py')));real=Path.read_text;target=OUT/'guard-no-write';fake=copy.deepcopy(c);fake['recipe_dependencies']={}
        def read(p,*a,**k):return json.dumps(fake) if p.resolve()==(OUT/'claim.json').resolve() else real(p,*a,**k)
        for missing in (None,*c['recipe_dependencies']):
            fake['recipe_dependencies']={} if missing is None else {p:v for p,v in c['recipe_dependencies'].items() if p!=missing}
            with patch.object(Path,'read_text',read),patch.dict('os.environ',{'ENVIRONMENT113_OUT':str(target)}):
                with self.assertRaisesRegex(AssertionError,'Missing recipe dependencies'):mod['main']()
            self.assertFalse(target.exists())

    def test_all_three_reimported_capture_models_and_frozen112_lighting_controls(self):
        controlpath=OUT.parent/'environment112/capture-neutral-general/manifest.json';control=json.loads(controlpath.read_text());core=Path(control['expanded_core']).read_text();self.assertEqual(sha(control['expanded_core']),control['expanded_core_sha256']);oldmodel=next(r for r in self.c['source_models'] if r['case']=='closed');oldout='OUT = Path(%r)'%str(Path(control['expanded_core']).parent);oldpath="path = Path(%r) / ('bloco_baixo_' + variant + '.glb')"%str(Path(oldmodel['path']).parent)
        for case,view in (('before','end'),('after','end'),('after','general')):
            folder=OUT/('capture-'+view)/case;m=json.loads((folder/'manifest.json').read_text());model=Path(oldmodel['path']) if case=='before' else OUT/'candidate/closed'/Path(oldmodel['path']).name;self.assertEqual(Path(m['record']['model']).resolve(),model.resolve());self.assertEqual(m['record']['model_sha256'],sha(model));self.assertEqual(m['adapter_sha256'],sha(Path(__file__).with_name('render_end113.py')));self.assertEqual(m['control_manifest_sha256'],sha(controlpath));self.assertEqual(m['expanded_core_sha256'],sha(m['expanded_core']));s=Path(m['expanded_core']).read_text();s=s.replace('OUT = Path(%r)'%str(folder),oldout,1).replace("path = Path(%r) / ('bloco_baixo_' + variant + '.glb')"%str(model.parent),oldpath,1)
            if view=='end':s=s.replace("'detail': ((8.65,-5.80,4.50),(8.09,-4.55,4.06),65)","'detail': ((5.20,-8.60,4.00),(7.50,-4.20,4.725),65)",1)
            self.assertEqual(s,core)
            for row in m['record']['renders']:self.assertEqual(sha(row['path']),row['sha256'])


if __name__=='__main__':
    suite=unittest.TestSuite([WhiteEnd113('test_right_white_shoulder_nominal_closed_shell_and_outward_normals')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(WhiteEnd113)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
