"""109 independently bound side contour/inverseUV/continuity and byte preservation."""
from pathlib import Path
from collections import Counter
import copy,hashlib,json,runpy,sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment109';RED='--baseline' in sys.argv
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:g=runpy.run_path(str(Path(__file__).with_name('test_panel96.py')))
finally:sys.argv=saved
h=g['h'];ids=g['ids'];arr=g['arr'];tri=g['tri'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
KNOTS=np.array([[4.10,0],[4.16,.0005],[4.185,.0012],[4.201,.0046],[4.214,.0028],[4.235,.0034],[4.262,.0008],[4.32,.0004],[4.39,.0013],[4.415,.0031],[4.432,.0022],[4.451,.0037],[4.47,.0011],[4.53,.0005],[4.61,.0008],[4.643,.0021],[4.658,.0014],[4.681,.0049],[4.695,.0033],[4.72,.0016],[4.754,.001],[4.82,.0005],[4.88,.0012],[4.903,.0038],[4.918,.0027],[4.946,.0042],[4.961,.0014],[5.025,.0004],[5.10,.0009],[5.133,.0022],[5.149,.0011],[5.172,.0036],[5.194,.0014],[5.215,.002],[5.25,.0005],[5.32,0]])
SLOTS=((1,1,[12,13,20,21]),(45,1,[2,3,4,5,8,9,10,11]))


def corners(a,p):
    ii=ids(a,p);v=np.concatenate([arr(a,p,k)[ii].reshape(len(ii),-1) for k in sorted(p['attributes'])],axis=1);return Counter(tuple(x) for x in v)


def undo(points):
    p=points.astype(float).copy();z0,z1=map(lambda x:float(np.float32(x)),(4.45,4.497));L=np.interp(p[:,:,1],KNOTS[:,0],KNOTS[:,1],left=0,right=0)*np.clip((p[:,:,2]-z0)/(z1-z0),0,1);left=p[:,:,0]<7.5;x=p[:,:,0].copy()
    lo,hi=map(lambda x:float(np.float32(x)),(6.85,6.917));d=hi-lo
    backleft=np.where(x>=hi-L,x+L,np.where(x<=lo,x,(x-L*lo/d)/(1-L/d)))
    lo,hi=map(lambda x:float(np.float32(x)),(8.083,8.15));d=hi-lo;L=L*.85
    backright=np.where(x<=lo+L,x-L,np.where(x>=hi,x,(x-L*hi/d)/(1-L/d)))
    p[:,:,0]=np.where(left,backleft,backright);return p


def contained(p,t):
    t=t.astype(float);e=t[1:]-t[0];n=np.cross(e[0],e[1]);length=np.linalg.norm(n)
    if abs(np.dot(p-t[0],n))/length>1e-6:return None
    uv=np.linalg.solve(e@e.T,e@(p-t[0]));w=np.r_[1-uv.sum(),uv];return w if w.min()>=-2e-5 and w.max()<=1+2e-5 else None


class SideEdge109(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=json.loads((OUT/'claim.json').read_text());cls.items=[]
        for row in cls.c['source_models']:
            old=h.Audit(Path(row['path']));new=h.Audit(Path(row['path']) if RED else OUT/'candidate'/row['case']/Path(row['path']).name)
            for a in (old,new):assert not a.run()['errors']
            cls.items.append((old,new))

    def test_required_geometry_side_contour_and_front_return_common_rim(self):
        for old,new in self.items:
            a=tri(new,new.doc['meshes'][1]['primitives'][1]).reshape(-1,3);b=tri(new,new.doc['meshes'][45]['primitives'][1]).reshape(-1,3)
            for y,_ in KNOTS[1:-1]:
                y=float(np.float32(y));amount=np.interp(y,KNOTS[:,0],KNOTS[:,1])
                for base,scale in ((6.917,-1),(8.083,.85)):
                    target=np.array((float(np.float32(base))+scale*amount,y,4.5));self.assertLess(float(np.linalg.norm(a-target,axis=1).min()),1e-6);self.assertLess(float(np.linalg.norm(b-target,axis=1).min()),1e-6)
            p=new.doc['meshes'][1]['primitives'][1];t=tri(new,p);front=t[np.isclose(t[:,:,2],4.5,atol=1e-7,rtol=0).all(axis=1)]
            self.assertFalse(h.ray((6.9155,4.681,4.7),(0,0,-1),front.tolist()));self.assertTrue(h.ray((6.910,4.681,4.7),(0,0,-1),front.tolist()));self.assertFalse(h.ray((8.085,4.681,4.7),(0,0,-1),front.tolist()));self.assertTrue(h.ray((8.090,4.681,4.7),(0,0,-1),front.tolist()))

    def test_inverse_coverage_uv_interpolation_and_bounded_side_only_displacement(self):
        for old,new in self.items:
            for mi,pi,selected in SLOTS:
                p=old.doc['meshes'][mi]['primitives'][pi];q=new.doc['meshes'][mi]['primitives'][pi];self.assertEqual(p['material'],q['material']);oldcounter=corners(old,p);newcounter=corners(new,q);self.assertEqual(sum((oldcounter-newcounter).values()),len(selected));src=tri(old,p)[selected];actual=tri(new,q);rest=undo(actual)
                for axis in range(3):
                    for plane in np.unique(src[:,:,axis]):
                        close=np.abs(rest[:,:,axis]-float(plane))<=5e-7;rest[:,:,axis][close]=float(plane)
                keys=sorted(q['attributes']);allattrs=np.concatenate([arr(new,q,k)[ids(new,q)].reshape(len(actual),-1) for k in keys],axis=1);oldkeys=set(oldcounter);area=0;observed=0
                for i,t in enumerate(rest):
                    if tuple(allattrs[i]) in oldkeys:continue
                    observed+=1;area+=np.linalg.norm(np.cross(t[1]-t[0],t[2]-t[0]))/2
                    for j,v in enumerate(t):
                        matches=[(k,w) for k,s in enumerate(src) if (w:=contained(v,s)) is not None];self.assertTrue(matches,(mi,pi,i,j,v))
                        for key in p['attributes']:
                            if key in ('POSITION','NORMAL','TANGENT'):continue
                            vals=arr(old,p,key)[ids(old,p)[selected]];got=arr(new,q,key)[ids(new,q)[i,j]];self.assertTrue(any(np.max(np.abs(w@vals[k]-got))<2e-5 for k,w in matches),(key,v))
                sourcearea=sum(np.linalg.norm(np.cross(t[1].astype(float)-t[0],t[2].astype(float)-t[0]))/2 for t in src);self.assertGreater(observed,len(selected));self.assertAlmostEqual(area,sourcearea,delta=2e-6)
                delta=actual-rest;self.assertLess(float(np.max(np.abs(delta[:,:,[1,2]]))),1e-12);self.assertGreaterEqual(float(delta[:,:,0].min()),-.004901);self.assertLessEqual(float(delta[:,:,0].max()),.004166)
                unchanged=(actual[:,:,1]<4.10)|(actual[:,:,1]>5.32)|(actual[:,:,2]<4.45);self.assertLess(float(np.max(np.abs(delta[:,:,0][unchanged]))),5e-7)

    def test_normals_tangents_no_degenerate_and_frame_depth_unaffected(self):
        for old,new in self.items:
            for mi,pi,_ in SLOTS:
                p=new.doc['meshes'][mi]['primitives'][pi];t=tri(new,p);n=arr(new,p,'NORMAL')[ids(new,p)];cross=np.cross(t[:,1].astype(float)-t[:,0],t[:,2].astype(float)-t[:,0]);self.assertTrue((np.einsum('ij,ikj->ik',cross,n)>0).all())
            self.assertEqual(new.stats['degenerate_triangles'],0);self.assertTrue(h.audit_tangent_basis(new)['passed'])

    def test_other_primitives_materials_images_oldbinary_exact(self):
        for old,new in self.items:
            scope={(mi,pi) for mi,pi,_ in SLOTS}
            for mi,m in enumerate(old.doc['meshes']):
                self.assertEqual(m['name'],new.doc['meshes'][mi]['name']);self.assertEqual(len(m['primitives']),len(new.doc['meshes'][mi]['primitives']))
                for pi,p in enumerate(m['primitives']):
                    if (mi,pi) not in scope:self.assertEqual(p,new.doc['meshes'][mi]['primitives'][pi])
            norm=copy.deepcopy(new.doc);norm['nodes'][0]['extras'].pop('environment109')
            for key in ('meshes','accessors','bufferViews','buffers'):norm[key]=copy.deepcopy(old.doc[key])
            self.assertEqual(norm,old.doc);self.assertEqual(new.doc['accessors'][:len(old.doc['accessors'])],old.doc['accessors']);self.assertEqual(new.doc['bufferViews'][:len(old.doc['bufferViews'])],old.doc['bufferViews'])
            def binary(p):
                b=p.read_bytes();n=int.from_bytes(b[12:16],'little');return b[28+n:]
            self.assertEqual(binary(new.path)[:len(binary(old.path))],binary(old.path))
            for im in old.doc['images']:self.assertEqual(bytes(new.view(im['bufferView'])[0]),bytes(old.view(im['bufferView'])[0]))

    def test_source_accepted_window_canonical14_and_stop_locked(self):
        c=self.c
        for k in ('source_delivery','accepted_window','reference'):self.assertEqual(sha(c[k]),c[k+'_sha256'])
        for row in c['source_models']:self.assertEqual(sha(row['path']),row['sha256'])
        for p,dig in json.loads(Path(c['source_delivery']).read_text())['sources'].items():self.assertEqual(sha(p),dig)
        for row in json.loads(Path(c['accepted_window']).read_text())['models']:self.assertEqual(sha(row['path']),row['sha256'])
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),c['STOP_sha256']);can=json.loads((ROOT/'output/soviet-housing-video-exterior/review-64/final-review-64.json').read_text());self.assertEqual(len(can['protected_models']),14)
        for p,dig in can['protected_models'].items():self.assertEqual(sha(p),dig)
        for row in can['records']:self.assertEqual(sha(row['model']),row['model_sha256'])


if __name__=='__main__':
    suite=unittest.TestSuite([SideEdge109('test_required_geometry_side_contour_and_front_return_common_rim')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(SideEdge109)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
