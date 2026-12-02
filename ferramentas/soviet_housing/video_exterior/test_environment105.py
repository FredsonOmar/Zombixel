"""105 independently bound upperedge transform and unaffected geometry."""
from pathlib import Path
from collections import Counter
import copy,hashlib,json,runpy,sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment105';RED='--baseline' in sys.argv
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:g=runpy.run_path(str(Path(__file__).with_name('test_panel96.py')))
finally:sys.argv=saved
h=g['h'];ids=g['ids'];arr=g['arr'];tri=g['tri'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
KNOTS=np.array([[6.94,0],[6.97,.0007],[7.004,.0013],[7.016,.001],[7.027,.0048],[7.034,.0037],[7.052,.0052],[7.063,.0028],[7.081,.0033],[7.103,.0011],[7.14,.0018],[7.17,.0006],[7.24,.0009],[7.267,.003],[7.278,.0022],[7.293,.0041],[7.31,.0057],[7.325,.0055],[7.339,.0027],[7.355,.0036],[7.376,.0014],[7.42,.0005],[7.49,.0009],[7.52,.0004],[7.56,.0017],[7.58,.0021],[7.597,.0008],[7.65,.0012],[7.701,.0006],[7.75,.0015],[7.776,.0032],[7.788,.0024],[7.803,.0073],[7.813,.0058],[7.831,.0064],[7.842,.0037],[7.855,.0042],[7.876,.0018],[7.91,.001],[7.957,.0006],[7.98,.0027],[7.995,.0019],[8.008,.0034],[8.022,.0008],[8.06,0]])
SLOTS=((1,1,[30,31]),(45,1,[30,31,36,37]))


def undo(points):
    p=points.astype(float).copy();back,full,top,front=map(lambda x:float(np.float32(x)),(4.45,4.497,5.46,5.413))
    L=np.interp(p[:,:,0],KNOTS[:,0],KNOTS[:,1],left=0,right=0)*np.clip((p[:,:,2]-back)/(full-back),0,1)
    y=p[:,:,1];rest=np.where(y<=front+L,y-L,(y-L*top/(top-front))/(1-L/(top-front)));p[:,:,1]=np.where(y>=top,y,rest)
    return p


def contained(p,t):
    t=t.astype(float)
    e=t[1:]-t[0];n=np.cross(e[0],e[1]);length=np.linalg.norm(n)
    if abs(np.dot(p-t[0],n))/length>1e-6:return None
    dot=e@e.T;rhs=e@(p-t[0]);uv=np.linalg.solve(dot,rhs);w=np.r_[1-uv.sum(),uv]
    return w if w.min()>=-2e-5 and w.max()<=1+2e-5 else None


def corners(a,p):
    keys=sorted(p['attributes']);ii=ids(a,p);attributes=[arr(a,p,key)[ii].reshape(len(ii),-1) for key in keys];v=np.concatenate(attributes,axis=1);return Counter(tuple(x) for x in v)


class Edge105(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=json.loads((OUT/'claim.json').read_text());cls.items=[]
        for row in cls.c['source_models']:
            old=h.Audit(Path(row['path']));new=h.Audit(Path(row['path']) if RED else OUT/'candidate'/row['case']/Path(row['path']).name)
            for a in (old,new):assert not a.run()['errors']
            cls.items.append((old,new))

    def test_required_real_upperedge_lift_not_material_only(self):
        for old,new in self.items:
            p=new.doc['meshes'][1]['primitives'][1];t=tri(new,p);front=t[np.isclose(t[:,:,2],4.5,atol=1e-7,rtol=0).all(axis=1)]
            self.assertGreater(len(front),2)
            for x,lift in ((7.052,.0052),(7.31,.0057),(7.803,.0073),(8.008,.0034)):
                target=np.array((float(np.float32(x)),float(np.float32(5.413))+lift,4.5));v=front.reshape(-1,3);dist=np.linalg.norm(v-target,axis=1);self.assertLess(float(dist.min()),1e-6)
            # Actual exported front edge is no longer the straight old baseline.
            self.assertTrue(h.ray((7.31,5.422,4.7),(0,0,-1),front.tolist()))
            self.assertFalse(h.ray((7.31,5.416,4.7),(0,0,-1),front.tolist()))

    def test_replacements_cover_old_surfaces_after_inverse_and_uv_interpolation(self):
        for old,new in self.items:
            for mi,pi,selected in SLOTS:
                p=old.doc['meshes'][mi]['primitives'][pi];q=new.doc['meshes'][mi]['primitives'][pi];self.assertEqual(p['material'],q['material']);oldcounter=corners(old,p);newcounter=corners(new,q);removed=oldcounter-newcounter;added=newcounter-oldcounter;self.assertEqual(sum(removed.values()),len(selected))
                src=tri(old,p)[selected];actual=tri(new,q);rest=undo(actual)
                # Inverting rounded FLOAT positions can put boundary samples a fraction
                # of a micrometre outside the original 3mm bevel. Snap axes only to
                # actual source FLOAT planes inside the existing export-error budget.
                for axis in range(3):
                    for plane in np.unique(src[:,:,axis]):
                        close=np.abs(rest[:,:,axis]-float(plane))<=5e-7
                        rest[:,:,axis][close]=float(plane)
                inverse_area=0;source_area=sum(np.linalg.norm(np.cross(t[1]-t[0],t[2]-t[0]))/2 for t in src);observed=0
                # Retained exact triangles need no reconstructed attributes.
                oldkeys=set(oldcounter)
                keys=sorted(q['attributes']);allattrs=np.concatenate([arr(new,q,key)[ids(new,q)].reshape(len(actual),-1) for key in keys],axis=1)
                for i,t in enumerate(rest):
                    if tuple(allattrs[i]) in oldkeys:continue
                    observed+=1;inverse_area+=np.linalg.norm(np.cross(t[1]-t[0],t[2]-t[0]))/2
                    for j,v in enumerate(t):
                        matches=[(k,w) for k,s in enumerate(src) if (w:=contained(v,s)) is not None];self.assertTrue(matches,(mi,pi,i,j,v))
                        for key in p['attributes']:
                            if key in ('POSITION','NORMAL','TANGENT'):continue
                            vals=arr(old,p,key)[ids(old,p)[selected]];got=arr(new,q,key)[ids(new,q)[i,j]];self.assertTrue(any(np.max(np.abs(w@vals[k]-got))<2e-5 for k,w in matches),(key,v))
                self.assertGreater(observed,len(selected));self.assertAlmostEqual(inverse_area,source_area,delta=2e-6)
                delta=actual-rest;self.assertLessEqual(float(delta[:,:,1].max()),.007301);self.assertGreaterEqual(float(delta[:,:,1].min()),-1e-6);self.assertLess(float(np.max(np.abs(delta[:,:,[0,2]]))),1e-12)

    def test_front_bevel_boundary_matches_and_normals_follow_winding(self):
        for old,new in self.items:
            a=tri(new,new.doc['meshes'][1]['primitives'][1]).reshape(-1,3);b=tri(new,new.doc['meshes'][45]['primitives'][1]).reshape(-1,3)
            for x,_ in KNOTS[1:-1]:
                x=float(np.float32(x));lift=np.interp(x,KNOTS[:,0],KNOTS[:,1]);target=np.array((x,float(np.float32(5.413))+lift,4.5))
                self.assertLess(float(np.linalg.norm(a-target,axis=1).min()),1e-6);self.assertLess(float(np.linalg.norm(b-target,axis=1).min()),1e-6)
            for mi,pi,_ in SLOTS:
                p=new.doc['meshes'][mi]['primitives'][pi];t=tri(new,p);n=arr(new,p,'NORMAL')[ids(new,p)];cross=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);self.assertTrue((np.einsum('ij,ikj->ik',cross,n)>0).all())
            self.assertTrue(h.audit_tangent_basis(new)['passed']);self.assertEqual(new.stats['degenerate_triangles'],0)

    def test_every_other_primitive_resource_and_approved_window_exact(self):
        for old,new in self.items:
            scope={(mi,pi) for mi,pi,_ in SLOTS}
            for mi,m in enumerate(old.doc['meshes']):
                self.assertEqual(m['name'],new.doc['meshes'][mi]['name']);self.assertEqual(len(m['primitives']),len(new.doc['meshes'][mi]['primitives']))
                for pi,p in enumerate(m['primitives']):
                    if (mi,pi) not in scope:self.assertEqual(p,new.doc['meshes'][mi]['primitives'][pi])
            norm=copy.deepcopy(new.doc);norm['nodes'][0]['extras'].pop('environment105')
            for key in ('meshes','accessors','bufferViews','buffers'):norm[key]=copy.deepcopy(old.doc[key])
            self.assertEqual(norm,old.doc);self.assertEqual(new.doc['materials'],old.doc['materials']);self.assertEqual(new.doc['images'],old.doc['images'])
            for im in old.doc['images']:self.assertEqual(bytes(new.view(im['bufferView'])[0]),bytes(old.view(im['bufferView'])[0]))
        c=self.c
        for k in ('source_delivery','accepted_window','reference'):self.assertEqual(sha(c[k]),c[k+'_sha256'])
        for row in c['source_models']:self.assertEqual(sha(row['path']),row['sha256'])
        for p,dig in json.loads(Path(c['source_delivery']).read_text())['sources'].items():self.assertEqual(sha(p),dig)
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),c['STOP_sha256']);can=json.loads((ROOT/'output/soviet-housing-video-exterior/review-64/final-review-64.json').read_text())
        for p,dig in can['protected_models'].items():self.assertEqual(sha(p),dig)
        for row in can['records']:self.assertEqual(sha(row['model']),row['model_sha256'])


if __name__=='__main__':
    suite=unittest.TestSuite([Edge105('test_required_real_upperedge_lift_not_material_only')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(Edge105)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
