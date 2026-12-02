"""101 independent slidingplanes/overlap/exactpreservation/negativecontrols."""
from pathlib import Path
from collections import Counter
import copy,hashlib,json,runpy,sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/sliding-window101';RED='--baseline' in sys.argv
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:prior=runpy.run_path(str(Path(__file__).with_name('test_panel96.py')),run_name='slide101helpers')
finally:sys.argv=saved
h=prior['h'];arr=prior['arr'];ids=prior['ids'];tri=prior['tri'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def sash_boxes(obj):
    bounds={}
    for m in obj.doc['meshes']:
        if not m['name'].startswith('first_window101_') or m['name'].endswith('visible_seals'):continue
        v=np.concatenate([tri(obj,p).reshape(-1,3) for p in m['primitives']]);bounds[m['name'][16:]]=(v.min(axis=0),v.max(axis=0))
    return bounds


def sliding_relation(bounds):
    assert len(bounds)==8
    leftlo,lefthi=bounds['left_right'];rightlo,righthi=bounds['right_left']
    assert rightlo[2]>lefthi[2]+.005
    overlap=min(lefthi[0],righthi[0])-max(leftlo[0],rightlo[0])
    assert abs(float(overlap)-.034)<1e-6
    return True


class Sliding101(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=json.loads((OUT/'claim.json').read_text());cls.items=[]
        for row in cls.c['source_models']:
            old=h.Audit(Path(row['path']));new=h.Audit(Path(row['path']) if RED else OUT/'candidate'/row['case']/Path(row['path']).name)
            for obj in (old,new):
                report=obj.run()
                if report['errors']:raise AssertionError(report['errors'])
            cls.items.append((old,new))

    def test_two_sash_planes_centraloverlap_closedprofiles_and_seal_inventory(self):
        for old,new in self.items:
            bounds=sash_boxes(new);self.assertTrue(sliding_relation(bounds))
            for side,x,X,z,Z in (('left',6.942,7.392,4.125,4.183),('right',7.342,8.058,4.189,4.247)):
                expect={side+'_left':((x,4.06,z),(x+.042,5.39,Z)),side+'_right':((X-.042,4.06,z),(X,5.39,Z)),side+'_bottom':((x+.042,4.06,z),(X-.042,4.102,Z)),side+'_top':((x+.042,5.348,z),(X-.042,5.39,Z))}
                for name,(lo,hi) in expect.items():
                    np.testing.assert_array_equal(bounds[name][0],np.float32(lo));np.testing.assert_array_equal(bounds[name][1],np.float32(hi));m=next(m for m in new.doc['meshes'] if m['name']=='first_window101_'+name);self.assertEqual(len(m['primitives']),1);p=m['primitives'][0];t=tri(new,p);self.assertEqual(len(t),20);self.assertEqual(new.doc['materials'][p['material']]['name'],'primary_window_white_frames')
                    edges=Counter(tuple(sorted((tuple(a),tuple(b)))) for f in t for a,b in zip(f,np.roll(f,-1,axis=0)));self.assertEqual(set(edges.values()),{2});normal=arr(new,p,'NORMAL')[ids(new,p)];cross=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);self.assertTrue((np.einsum('ij,ikj->ik',cross,normal)>0).all());volume=float(np.einsum('ij,ij->i',t[:,0],np.cross(t[:,1],t[:,2])).sum()/6);self.assertGreater(volume,0)
            # Actual front queries at two separate meeting stiles demonstrate depth.
            for name,x,front in (('left_right',7.381,4.183),('right_left',7.352,4.247)):
                m=next(m for m in new.doc['meshes'] if m['name']=='first_window101_'+name);hit=h.ray((x,4.72,4.5),(0,0,-1),tri(new,m['primitives'][0]).tolist());self.assertTrue(hit);self.assertAlmostEqual(4.5-hit[0],front,delta=5e-7)
            m=next(m for m in new.doc['meshes'] if m['name']=='first_window101_visible_seals');t=tri(new,m['primitives'][0]);self.assertEqual(len(t),96);self.assertEqual(new.doc['materials'][m['primitives'][0]['material']]['name'],'recess_shadow');self.assertTrue((t[:,:,0]>=np.float32(6.982)).all());self.assertTrue((t[:,:,0]<=np.float32(8.020)).all());self.assertTrue((t[:,:,1]>=np.float32(4.1)).all());self.assertTrue((t[:,:,1]<=np.float32(5.35)).all())

    def test_coplanar_or_nocentraloverlap_controls_are_rejected(self):
        for old,new in self.items:
            boxes=sash_boxes(new);self.assertTrue(sliding_relation(boxes))
            coplanar=copy.deepcopy(boxes)
            for name,(lo,hi) in coplanar.items():
                if name.startswith('right'):lo[2]-=.064;hi[2]-=.064
            with self.assertRaises(AssertionError):sliding_relation(coplanar)
            gap=copy.deepcopy(boxes)
            for name,(lo,hi) in gap.items():
                if name.startswith('right'):lo[0]+=.15;hi[0]+=.15
            with self.assertRaises(AssertionError):sliding_relation(gap)

    def test_rightglass_depth_fit_and_oldfixeddivider_removed_not_allwindows(self):
        for old,new in self.items:
            mats={m['name']:i for i,m in enumerate(old.doc['materials'])};get=lambda obj,role:next(p for m in obj.doc['meshes'] for p in m['primitives'] if p['material']==mats[role])
            lold,lnew=get(old,'first_window98_left_glazing'),get(new,'first_window98_left_glazing');self.assertEqual(lnew,lold)
            a,b=get(old,'first_window98_right_glazing'),get(new,'first_window98_right_glazing');before=tri(old,a);actual=tri(new,b);np.testing.assert_array_equal(actual.min(axis=(0,1)),np.float32((7.384,4.09,4.205)));np.testing.assert_array_equal(actual.max(axis=(0,1)),np.float32((8.02,5.36,4.223)))
            sx=(8.02-7.384)/float(before[:,:,0].max()-before[:,:,0].min());expected=before.astype(float).copy();expected[:,:,0]=(before[:,:,0].astype(float)-float(before[:,:,0].min()))*sx+7.384;expected[:,:,2]+=.064;np.testing.assert_allclose(actual,expected,rtol=0,atol=5e-7)
            for key in a['attributes']:
                if key=='POSITION':continue
                expected_attribute=arr(old,a,key)[ids(old,a)].astype(float).copy()
                if key=='NORMAL':
                    expected_attribute[:,:,0]/=sx;expected_attribute/=np.linalg.norm(expected_attribute,axis=2)[:,:,None]
                elif key=='TANGENT':
                    normal=arr(old,a,'NORMAL')[ids(old,a)].astype(float).copy();normal[:,:,0]/=sx;normal/=np.linalg.norm(normal,axis=2)[:,:,None]
                    tangent=expected_attribute[:,:,:3];tangent[:,:,0]*=sx;tangent-=normal*np.sum(normal*tangent,axis=2)[:,:,None];tangent/=np.linalg.norm(tangent,axis=2)[:,:,None]
                np.testing.assert_allclose(arr(new,b,key)[ids(new,b)],expected_attribute,rtol=0,atol=1e-6)
            p=old.doc['meshes'][37]['primitives'][0];q=new.doc['meshes'][37]['primitives'][0];original=ids(old,p);mask=np.ones(len(original),dtype=bool);mask[700:728]=False;np.testing.assert_array_equal(ids(new,q),original[mask]);self.assertEqual({k:v for k,v in p.items() if k!='indices'},{k:v for k,v in q.items() if k!='indices'})

    def test_exact_nonscope_resources_geometry_and_scope_locks(self):
        for old,new in self.items:
            for mi,m in enumerate(old.doc['meshes']):
                if 128<=mi<=135:continue
                nm=new.doc['meshes'][mi];self.assertEqual(nm['name'],m['name']);self.assertEqual(len(nm['primitives']),len(m['primitives']))
                for pi,p in enumerate(m['primitives']):
                    if (mi,pi)==(37,0) or old.doc['materials'][p['material']]['name']=='first_window98_right_glazing':continue
                    self.assertEqual(nm['primitives'][pi],p)
            self.assertEqual(len(new.doc['meshes']),len(old.doc['meshes'])+1);self.assertEqual(new.doc['materials'],old.doc['materials']);self.assertEqual(new.doc['images'],old.doc['images']);self.assertEqual(len(new.doc['images']),40)
            for im in old.doc['images']:self.assertEqual(bytes(new.view(im['bufferView'])[0]),bytes(old.view(im['bufferView'])[0]))
            self.assertEqual(new.doc['accessors'][:len(old.doc['accessors'])],old.doc['accessors']);self.assertEqual(new.doc['bufferViews'][:len(old.doc['bufferViews'])],old.doc['bufferViews'])
            def binary(obj):
                b=obj.path.read_bytes();n=int.from_bytes(b[12:16],'little');return b[28+n:]
            self.assertEqual(binary(new)[:len(binary(old))],binary(old));norm=copy.deepcopy(new.doc);norm['nodes']=norm['nodes'][:-1];norm['nodes'][0]['children']=norm['nodes'][0]['children'][:-1];norm['nodes'][0]['extras'].pop('sliding_window101')
            for i,node in enumerate(old.doc['nodes']):
                if 128<=node.get('mesh',-1)<=135:norm['nodes'][i]=copy.deepcopy(node)
            for key in ('meshes','accessors','bufferViews','buffers'):norm[key]=copy.deepcopy(old.doc[key])
            self.assertEqual(norm,old.doc);self.assertTrue(h.audit_tangent_basis(new)['passed']);self.assertEqual(new.stats['degenerate_triangles'],0)
        for row in self.c['source_models']:self.assertEqual(sha(row['path']),row['sha256'])
        for key in ('reference','reference_provenance','previous_delivery','top_approval','door_closure','cabinet_closure','canonical_receipt'):self.assertEqual(sha(self.c[key]),self.c[key+'_sha256'])
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),self.c['STOP_sha256'])
        for p,dig in json.loads(Path(self.c['previous_delivery']).read_text())['sources'].items():self.assertEqual(sha(p),dig)
        can=json.loads(Path(self.c['canonical_receipt']).read_text());self.assertEqual(len(can['protected_models']),14)
        for p,dig in can['protected_models'].items():self.assertEqual(sha(p),dig)
        for row in can['records']:self.assertEqual(sha(row['model']),row['model_sha256'])


if __name__=='__main__':
    suite=unittest.TestSuite([Sliding101('test_two_sash_planes_centraloverlap_closedprofiles_and_seal_inventory')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(Sliding101)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
