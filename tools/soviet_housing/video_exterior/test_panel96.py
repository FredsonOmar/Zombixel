"""Independent96 cosmetic layout/box geometry/preservation, not functional QA."""
from pathlib import Path
from collections import Counter
import copy,hashlib,json,runpy,sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/intercom-panel96'
RED='--baseline' in sys.argv
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:prior=runpy.run_path(str(Path(__file__).with_name('test_fidelity65.py')),run_name='panel96audit')
finally:sys.argv=saved
h=prior['h'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def arr(obj,p,key):return np.asarray(obj.accessor(p['attributes'][key])[1])
def ids(obj,p):return np.asarray(obj.accessor(p['indices'])[1]).reshape(-1,3)
def tri(obj,p):return arr(obj,p,'POSITION')[ids(obj,p)]
def mask(t):return ((t[:,:,0]>=5.49)&(t[:,:,0]<=5.93)&(t[:,:,1]>=1.34)&(t[:,:,1]<=2.55)&(t[:,:,2]>=4.49)&(t[:,:,2]<=4.81)).all(axis=1)


class Panel96(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=json.loads((OUT/'claim.json').read_text());cls.items=[]
        for row in cls.c['source_models']:
            old=h.Audit(Path(row['path']));new=h.Audit(Path(row['path']) if RED else OUT/'candidate'/row['case']/Path(row['path']).name)
            for obj in (old,new):
                report=obj.run()
                if report['errors']:raise AssertionError(report['errors'])
            cls.items.append((old,new))

    def test_visible_layout_cohesive_cabinet_and_closed_oriented_boxes(self):
        fixed=('body','left_rim','right_rim','top_rim','bottom_rim','front','lower_plate','bottom_divider','middle_divider','top_left_meter','meter_display','top_right_strip','middle_right_plate','middle_right_label','dark_middle_module','dark_middle_lower_lip','lower_paper','paper_header','keypad_face','keypad_display','lower_small_indicator')
        names=set(fixed)|{'paper_line%02d'%j for j in range(8)}|{'key%d%d'%(r,c) for r in range(4) for c in range(3)}
        # Design targets specified independently; QA never reads builder tables.
        bounds={'body':((5.36,1.50,4.495),(6.,2.58,4.73)),'lower_plate':((5.384,1.86,4.742),(5.976,2.20,4.754)),'top_left_meter':((5.396,2.39,4.742),(5.58,2.548,4.760)),'lower_paper':((5.407,1.908,4.754),(5.592,2.166,4.760)),'keypad_face':((5.619,1.937,4.754),(5.772,2.105,4.766))}
        for old,new in self.items:
            meshes={m['name'][16:]:m for m in new.doc['meshes'] if m['name'].startswith('primary_panel96_')};self.assertEqual(set(meshes),names)
            self.assertEqual(len(meshes),41)
            for name,m in meshes.items():
                self.assertEqual(len(m['primitives']),1);p=m['primitives'][0];t=tri(new,p);self.assertEqual(len(t),12)
                lo=t.min(axis=(0,1));hi=t.max(axis=(0,1));self.assertTrue((hi>lo).all());center=(lo+hi)/2
                self.assertTrue((lo>=np.float32((5.36,1.5,4.495))).all());self.assertTrue((hi<=np.float32((6.,2.58,4.785))).all())
                self.assertEqual(len(set(map(tuple,t.reshape(-1,3)))),8)
                edges=Counter(tuple(sorted((tuple(a),tuple(b)))) for f in t for a,b in zip(f,np.roll(f,-1,axis=0)));self.assertEqual(set(edges.values()),{2})
                cross=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);self.assertTrue((np.einsum('ij,ij->i',cross,t.mean(axis=1)-center)>0).all())
                normals=arr(new,p,'NORMAL')[ids(new,p)];self.assertTrue((np.einsum('ij,ikj->ik',cross,normals)>0).all())
                if name in bounds:
                    np.testing.assert_array_equal(lo,np.float32(bounds[name][0]));np.testing.assert_array_equal(hi,np.float32(bounds[name][1]))
                role=new.doc['materials'][p['material']]['name']
                if name in ('body','left_rim','right_rim','top_rim','bottom_rim','front','bottom_divider','middle_divider'):expected='panel96_brown'
                elif name in ('meter_display','dark_middle_module','dark_middle_lower_lip','keypad_face','lower_small_indicator'):expected='recess_shadow'
                elif name in ('lower_paper','middle_right_label'):expected='panel96_paper'
                elif name=='paper_header' or name.startswith('paper_line'):expected='panel96_ink'
                elif name=='keypad_display':expected='panel96_screen'
                else:expected='panel96_plate'
                self.assertEqual(role,expected)
            paper=tri(new,meshes['lower_paper']['primitives'][0]);keypad=tri(new,meshes['keypad_face']['primitives'][0]);self.assertLess(paper[:,:,0].max(),keypad[:,:,0].min())
            # Existing pier may hide far-right facade; no move to expose concealed parts.
            self.assertEqual(new.doc['nodes'][0]['extras']['panel96']['parts'],41)

    def test_exact_noncabinet_preservation_old_materials_images_and_tangents(self):
        for old,new in self.items:
            removed=0;changed=[]
            for mi,m in enumerate(old.doc['meshes']):
                for pi,p in enumerate(m['primitives']):
                    selected=mask(tri(old,p));removed+=int(selected.sum());q=new.doc['meshes'][mi]['primitives'][pi]
                    if selected.any():changed.append((mi,pi))
                    if mi==50:continue
                    if selected.any():
                        np.testing.assert_array_equal(ids(new,q),ids(old,p)[~selected]);self.assertEqual({k:v for k,v in q.items() if k!='indices'},{k:v for k,v in p.items() if k!='indices'})
                    else:self.assertEqual(q,p)
            self.assertEqual(removed,392);self.assertEqual(changed,[(3,0),(14,0),(16,0),(33,0),(34,0),(50,0)])
            self.assertEqual(len(new.doc['meshes'])-len(old.doc['meshes']),40)
            self.assertEqual(new.doc['materials'][:len(old.doc['materials'])],old.doc['materials']);self.assertEqual(len(new.doc['materials'])-len(old.doc['materials']),5)
            self.assertEqual(new.doc['images'],old.doc['images']);self.assertEqual(len(new.doc['images']),35)
            for image in old.doc['images']:self.assertEqual(bytes(new.view(image['bufferView'])[0]),bytes(old.view(image['bufferView'])[0]))
            def blob(o):
                data=o.path.read_bytes();n=int.from_bytes(data[12:16],'little');return data[28+n:]
            self.assertEqual(blob(new)[:len(blob(old))],blob(old))
            norm=copy.deepcopy(new.doc)
            for key in ('nodes','meshes','materials','bufferViews','accessors','buffers'):norm[key]=copy.deepcopy(old.doc[key])
            self.assertEqual(norm,old.doc)
            oldnodes=copy.deepcopy(new.doc['nodes'][:len(old.doc['nodes'])]);oldnodes[0]['children']=oldnodes[0]['children'][:len(old.doc['nodes'][0]['children'])];oldnodes[0]['extras'].pop('panel96')
            ni=next(i for i,n in enumerate(old.doc['nodes']) if n.get('mesh')==50);oldnodes[ni]=copy.deepcopy(old.doc['nodes'][ni]);self.assertEqual(oldnodes,old.doc['nodes'])
            self.assertTrue(h.audit_tangent_basis(new)['passed']);self.assertEqual(new.stats['degenerate_triangles'],0)
            self.assertEqual(new.doc['nodes'][0]['extras'].get('door_inward95_pose'),old.doc['nodes'][0]['extras'].get('door_inward95_pose'))
            print('PANEL96_DELTA',str(new.path),'removed',392,'added',492,'net',100,flush=True)

    def test_previous95_scope_locks_STOP_canonical_and14protected(self):
        for row in self.c['source_models']:self.assertEqual(sha(row['path']),row['sha256'])
        for key in ('reference','previous_delivery','top_approval','door_closure','canonical_receipt'):self.assertEqual(sha(self.c[key]),self.c[key+'_sha256'])
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),self.c['STOP_sha256'])
        prev=json.loads(Path(self.c['previous_delivery']).read_text())
        for path,digest in prev['sources'].items():self.assertEqual(sha(path),digest)
        canonical=json.loads(Path(self.c['canonical_receipt']).read_text())
        for row in canonical['records']:self.assertEqual(sha(row['model']),row['model_sha256'])
        self.assertEqual(len(canonical['protected_models']),14)
        for path,digest in canonical['protected_models'].items():self.assertEqual(sha(path),digest)


if __name__=='__main__':
    suite=unittest.TestSuite([Panel96('test_visible_layout_cohesive_cabinet_and_closed_oriented_boxes')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(Panel96)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
