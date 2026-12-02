"""106 independent projecting sill section, actual wholeassembly visibility and locks."""
from pathlib import Path
from collections import Counter
import copy,hashlib,json,runpy,sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment106';RED='--baseline' in sys.argv
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:g=runpy.run_path(str(Path(__file__).with_name('test_panel96.py')))
finally:sys.argv=saved
h=g['h'];ids=g['ids'];arr=g['arr'];tri=g['tri'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
POLY=((4.005,4.17),(4.075,4.17),(4.052,4.632),(4.052,4.66),(4.015,4.66),(4.005,4.642))


class ProjectingSill106(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=json.loads((OUT/'claim.json').read_text());cls.items=[]
        for row in cls.c['source_models']:
            old=h.Audit(Path(row['path']));new=h.Audit(Path(row['path']) if RED else OUT/'candidate'/row['case']/Path(row['path']).name)
            for a in (old,new):assert not a.run()['errors']
            cls.items.append((old,new))

    def test_actual_projection_nominal_crosssection_rear_contact_and_closed_shell(self):
        expected={(float(np.float32(x)),float(np.float32(y)),float(np.float32(z))) for x in (6.85,8.15) for y,z in POLY}
        for old,new in self.items:
            self.assertEqual(new.doc['meshes'][136]['name'],'first_window_sill100');p=new.doc['meshes'][136]['primitives'][0];t=tri(new,p);self.assertEqual(len(t),20);self.assertEqual(set(map(tuple,t.reshape(-1,3))),expected)
            self.assertAlmostEqual(float(t[:,:,2].max())-4.5,.16,delta=5e-7);self.assertEqual(new.doc['materials'][p['material']]['name'],'primary_window_white_frames');edges=Counter(tuple(sorted((tuple(a),tuple(b)))) for f in t for a,b in zip(f,np.roll(f,-1,axis=0)));self.assertEqual(set(edges.values()),{2})
            cross=np.cross(t[:,1].astype(float)-t[:,0],t[:,2].astype(float)-t[:,0]);n=arr(new,p,'NORMAL')[ids(new,p)];self.assertTrue((np.einsum('ij,ikj->ik',cross,n)>0).all());poly=np.array(POLY,float);area=abs(np.dot(poly[:,0],np.roll(poly[:,1],-1))-np.dot(poly[:,1],np.roll(poly[:,0],-1)))/2;v=t.astype(float);vol=float(np.einsum('ij,ij->i',v[:,0],np.cross(v[:,1],v[:,2])).sum()/6);self.assertAlmostEqual(vol,area*1.3,delta=5e-7)
            oldt=tri(old,old.doc['meshes'][136]['primitives'][0]);actualrear={tuple(p) for p in t.reshape(-1,3) if p[2]==np.float32(4.17)};oldrear={tuple(p) for p in oldt.reshape(-1,3) if p[2]==np.float32(4.17)};self.assertEqual(actualrear,oldrear)
            for x in (6.90,7.2,7.5,7.8,8.1):
                for z in (4.20,4.40,4.55,4.64):
                    hit=h.ray((x,4.20,z),(0,-1,0),t.tolist());self.assertTrue(hit);y=4.075-(z-4.17)*.023/.462 if z<4.632 else 4.052;self.assertAlmostEqual(4.2-hit[0],y,delta=7e-7)

    def test_first_visible_surface_is_sill_beyond_actual_wall_not_buried(self):
        for old,new in self.items:
            # All primitives whose actual triangle bounds cross tested sightlines,
            # not only a sill AABB or a visibility-filtered render assembly.
            assembly=[];sil=tri(new,new.doc['meshes'][136]['primitives'][0])
            for m in new.doc['meshes']:
                for p in m['primitives']:
                    t=tri(new,p);lo=t.min(axis=1);hi=t.max(axis=1);mask=(lo[:,0]<8.11)&(hi[:,0]>6.89)&(lo[:,1]<=4.05)&(hi[:,1]>=4.02)&(hi[:,2]>=4.0)&(lo[:,2]<=5.0);assembly.extend(t[mask].tolist())
            for x in (6.9,7.2,7.5,7.8,8.1):
                for y in (4.02,4.045):
                    hit=h.ray((x,y,5.0),(0,0,-1),assembly);self.assertTrue(hit);self.assertAlmostEqual(5-hit[0],4.66,delta=7e-7)
            # Moving the entire new sill behind the facade must break projection.
            buried=sil.copy();buried[:,:,2]-=.25
            self.assertLess(float(buried[:,:,2].max())-4.5,0)
            oldt=tri(old,old.doc['meshes'][136]['primitives'][0]);self.assertLess(float(oldt[:,:,2].max())-4.5,0)

    def test_all_nonsill_geometry_materials_images_acceptedwindow_exact(self):
        for old,new in self.items:
            self.assertEqual(len(new.doc['meshes']),len(old.doc['meshes']));self.assertEqual(len(new.doc['meshes'][136]['primitives']),1)
            for mi,m in enumerate(old.doc['meshes']):
                if mi!=136:self.assertEqual(new.doc['meshes'][mi],m)
            norm=copy.deepcopy(new.doc);norm['meshes'][136]=copy.deepcopy(old.doc['meshes'][136]);norm['nodes'][0]['extras'].pop('environment106')
            for key in ('accessors','bufferViews','buffers'):norm[key]=copy.deepcopy(old.doc[key])
            self.assertEqual(norm,old.doc);self.assertEqual(new.doc['accessors'][:len(old.doc['accessors'])],old.doc['accessors']);self.assertEqual(new.doc['bufferViews'][:len(old.doc['bufferViews'])],old.doc['bufferViews'])
            for im in old.doc['images']:self.assertEqual(bytes(new.view(im['bufferView'])[0]),bytes(old.view(im['bufferView'])[0]))
            def binary(p):
                b=p.read_bytes();n=int.from_bytes(b[12:16],'little');return b[28+n:]
            self.assertEqual(binary(new.path)[:len(binary(old.path))],binary(old.path));self.assertEqual(new.stats['triangles'],old.stats['triangles']);self.assertEqual(new.stats['degenerate_triangles'],0);self.assertTrue(h.audit_tangent_basis(new)['passed'])

    def test_sources_locked_approval_canonical14_and_stop(self):
        c=self.c
        for k in ('source_delivery','accepted_window','reference'):self.assertEqual(sha(c[k]),c[k+'_sha256'])
        for row in c['source_models']:self.assertEqual(sha(row['path']),row['sha256'])
        for p,dig in json.loads(Path(c['source_delivery']).read_text())['sources'].items():self.assertEqual(sha(p),dig)
        accepted=json.loads(Path(c['accepted_window']).read_text())
        for row in accepted['models']:self.assertEqual(sha(row['path']),row['sha256'])
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),c['STOP_sha256']);can=json.loads((ROOT/'output/soviet-housing-video-exterior/review-64/final-review-64.json').read_text());self.assertEqual(len(can['protected_models']),14)
        for p,dig in can['protected_models'].items():self.assertEqual(sha(p),dig)
        for row in can['records']:self.assertEqual(sha(row['model']),row['model_sha256'])


if __name__=='__main__':
    suite=unittest.TestSuite([ProjectingSill106('test_actual_projection_nominal_crosssection_rear_contact_and_closed_shell')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(ProjectingSill106)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
