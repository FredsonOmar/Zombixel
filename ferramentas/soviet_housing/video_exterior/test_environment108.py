"""108 independent fixed nominal rim samples, shell/rays and non-sill byte locks."""
from pathlib import Path
from collections import Counter
import copy,hashlib,json,runpy,sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment108';RED='--baseline' in sys.argv
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:g=runpy.run_path(str(Path(__file__).with_name('test_panel96.py')))
finally:sys.argv=saved
h=g['h'];ids=g['ids'];arr=g['arr'];tri=g['tri'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
ANGLES=np.linspace(0,np.pi/2,7)
ARC=np.stack((4.046+.006*np.cos(ANGLES),4.654+.006*np.sin(ANGLES)),axis=1)
SECTION=np.vstack(([(4.005,4.17),(4.075,4.17),(4.052,4.632)],ARC,[(4.015,4.66),(4.005,4.642)]))
LEFT=[(6.868-.018*np.cos(a),.018-.018*np.sin(a)) for a in ANGLES]
STATIONS=LEFT+[(15-x,d) for x,d in LEFT[::-1]]
EXPECTED={(float(np.float32(x)),float(np.float32(y)),float(np.float32(z-d*max(0,min(1,(z-4.632)/.028))))) for x,d in STATIONS for y,z in SECTION}


def binary(p):
    b=p.read_bytes();n=int.from_bytes(b[12:16],'little');return b[28+n:]


class RoundedSill108(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=json.loads((OUT/'claim.json').read_text());cls.items=[]
        for row in cls.c['source_models']:
            old=h.Audit(Path(row['path']));new=h.Audit(Path(row['path']) if RED else OUT/'candidate'/row['case']/Path(row['path']).name)
            for a in (old,new):assert not a.run()['errors']
            cls.items.append((old,new))

    def test_nominal_leading_arc_and_plan_corner_stations_closed_oriented_shell(self):
        for old,new in self.items:
            self.assertEqual(new.doc['meshes'][136]['name'],'first_window_sill100');p=new.doc['meshes'][136]['primitives'][0];t=tri(new,p);self.assertEqual(t.shape,(332,3,3));self.assertEqual(set(map(tuple,t.reshape(-1,3))),EXPECTED)
            edges=Counter((tuple(a),tuple(b)) for f in t for a,b in zip(f,np.roll(f,-1,axis=0)));self.assertTrue(all(v==1 and edges[(b,a)]==1 for (a,b),v in edges.items()));cross=np.cross(t[:,1].astype(float)-t[:,0],t[:,2].astype(float)-t[:,0]);normals=arr(new,p,'NORMAL')[ids(new,p)];self.assertTrue((np.einsum('ij,ikj->ik',cross,normals)>0).all());self.assertTrue(np.allclose(normals,cross[:,None,:]/np.linalg.norm(cross,axis=1)[:,None,None],atol=2e-7,rtol=0))
            def volume(f):
                f=f.astype(float);return float(np.einsum('ij,ij->i',f[:,0],np.cross(f[:,1],f[:,2])).sum()/6)
            v=volume(t);oldv=volume(tri(old,old.doc['meshes'][136]['primitives'][0]));self.assertGreater(v,oldv*.97);self.assertLess(v,oldv)
            rear=t.reshape(-1,3);rear=rear[rear[:,2]==np.float32(4.17)];self.assertEqual(set(rear[:,1]),{np.float32(4.005),np.float32(4.075)});self.assertEqual(set(rear[:,0]),{np.float32(x) for x,d in STATIONS});self.assertAlmostEqual(float(t[:,:,2].max())-4.5,.16,delta=5e-7)
            changed=t.copy();changed[0,0,2]+=.001;self.assertNotEqual(set(map(tuple,changed.reshape(-1,3))),EXPECTED)

    def test_firsthit_plan_corner_taper_and_upper_roll_actual_assembly(self):
        for old,new in self.items:
            p=new.doc['meshes'][136]['primitives'][0];sill=tri(new,p);assembly=[]
            for m in new.doc['meshes']:
                for q in m['primitives']:
                    t=tri(new,q);lo=t.min(axis=1);hi=t.max(axis=1);mask=(lo[:,0]<8.16)&(hi[:,0]>6.84)&(lo[:,1]<=4.052)&(hi[:,1]>=4.02)&(hi[:,2]>=4.0)&(lo[:,2]<=5.0);assembly.extend(t[mask].tolist())
            for x,d in STATIONS:
                hit=h.ray((float(np.float32(x)),4.030,5.0),(0,0,-1),assembly);self.assertTrue(hit);self.assertAlmostEqual(5-hit[0],float(np.float32(4.66-d)),delta=6e-7)
            for y in (4.047,4.049,4.051):
                z=float(np.interp(y,ARC[::-1,0],ARC[::-1,1]));hit=h.ray((7.5,y,5.0),(0,0,-1),assembly);self.assertTrue(hit);self.assertAlmostEqual(5-hit[0],z,delta=8e-7);self.assertLess(5-hit[0],4.66-1e-5)
            for x in (6.90,7.5,8.1):
                for z in (4.20,4.40,4.64):
                    hit=h.ray((x,4.2,z),(0,-1,0),sill.tolist());self.assertTrue(hit);expect=4.075-(z-4.17)*.023/.462 if z<4.632 else 4.052;self.assertAlmostEqual(4.2-hit[0],expect,delta=7e-7)

    def test_all_nonsill_geometry_images_materials_color107_and_acceptedleaf_exact(self):
        for old,new in self.items:
            self.assertEqual(len(new.doc['meshes']),len(old.doc['meshes']));self.assertEqual(len(new.doc['meshes'][136]['primitives']),1)
            for mi,m in enumerate(old.doc['meshes']):
                if mi!=136:self.assertEqual(new.doc['meshes'][mi],m)
            norm=copy.deepcopy(new.doc);norm['meshes'][136]=copy.deepcopy(old.doc['meshes'][136]);norm['nodes'][0]['extras'].pop('environment108')
            for key in ('accessors','bufferViews','buffers'):norm[key]=copy.deepcopy(old.doc[key])
            self.assertEqual(norm,old.doc);self.assertEqual(new.doc['accessors'][:len(old.doc['accessors'])],old.doc['accessors']);self.assertEqual(new.doc['bufferViews'][:len(old.doc['bufferViews'])],old.doc['bufferViews']);self.assertEqual(binary(new.path)[:len(binary(old.path))],binary(old.path))
            for im in old.doc['images']:self.assertEqual(bytes(new.view(im['bufferView'])[0]),bytes(old.view(im['bufferView'])[0]))
            self.assertEqual(new.stats['triangles'],old.stats['triangles']+312);self.assertEqual(new.stats['degenerate_triangles'],0);self.assertTrue(h.audit_tangent_basis(new)['passed'])

    def test_locked_sources_acceptedwindow_canonical14_and_stop(self):
        c=self.c
        for k in ('source_delivery','accepted_window','reference'):self.assertEqual(sha(c[k]),c[k+'_sha256'])
        for row in c['source_models']:self.assertEqual(sha(row['path']),row['sha256'])
        for p,dig in json.loads(Path(c['source_delivery']).read_text())['sources'].items():self.assertEqual(sha(p),dig)
        for row in json.loads(Path(c['accepted_window']).read_text())['models']:self.assertEqual(sha(row['path']),row['sha256'])
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),c['STOP_sha256']);can=json.loads((ROOT/'output/soviet-housing-video-exterior/review-64/final-review-64.json').read_text());self.assertEqual(len(can['protected_models']),14)
        for p,dig in can['protected_models'].items():self.assertEqual(sha(p),dig)
        for row in can['records']:self.assertEqual(sha(row['model']),row['model_sha256'])


if __name__=='__main__':
    suite=unittest.TestSuite([RoundedSill108('test_nominal_leading_arc_and_plan_corner_stations_closed_oriented_shell')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(RoundedSill108)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
