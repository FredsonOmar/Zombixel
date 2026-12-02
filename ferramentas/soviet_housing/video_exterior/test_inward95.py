"""95 insidehardware, inwarddirection, unchangedbacking andclosed94 checks."""
from pathlib import Path
import copy,hashlib,json,math,runpy,sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/inward-door95';RED='--baseline' in sys.argv
p=runpy.run_path(str(Path(__file__).with_name('test_fidelity65.py')),run_name='inward95audit');h=p['h'];records=p['records'];q=runpy.run_path(str(Path(__file__).with_name('test_fit91.py')),run_name='inward95parts');parts=q['parts'];expanded=q['expanded'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def inner(obj,side):
    m=next((m for m in obj.doc['meshes'] if m['name']=='primary_'+side+'_inside_handle95'),None)
    return None if m is None else m['primitives'][0]


def slots(obj,pr):return next((mi,pi) for mi,m in enumerate(obj.doc['meshes']) for pi,v in enumerate(m['primitives']) if v is pr)


class Inward95(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=json.loads((OUT/'claim.json').read_text());source=Path(cls.c['source']['path']);cls.old=h.Audit(source);cls.closed=h.Audit(source if RED else OUT/'candidate/closed'/source.name);cls.open=h.Audit(source if RED else OUT/'candidate/inward'/source.name)
        for obj in (cls.old,cls.closed,cls.open):
            result=obj.run()
            if result['errors']:raise AssertionError(result['errors'])

    def test_two_inside_handles_onoppositeface_sameheight_nooutsidechanges(self):
        c=self.closed;r,l=parts(c)
        for side,outer in (('right',r[2]),('left',l[2])):
            inside=inner(c,side);self.assertIsNotNone(inside);self.assertEqual(c.doc['accessors'][inside['indices']]['count'],84)
            for key in outer['attributes']:
                expected=expanded(c,outer,key)[:,[0,2,1]].astype(float).copy()
                if key=='POSITION':expected[:,:,2]=8.54-expected[:,:,2]
                elif key=='NORMAL':expected[:,:,2]*=-1
                elif key=='TANGENT':expected[:,:,2]*=-1;expected[:,:,3]*=-1
                np.testing.assert_allclose(expanded(c,inside,key),expected,rtol=0,atol=1e-6)
            v=expanded(c,inside,'POSITION').reshape(-1,3);self.assertAlmostEqual(float(v[:,2].min()),4.212,delta=1e-6);self.assertAlmostEqual(float(v[:,2].max()),4.252,delta=1e-6);self.assertAlmostEqual(float((v[:,1].min()+v[:,1].max())/2),1.73,delta=1e-6)
        before,after=records(self.old),records(c);self.assertFalse(before-after);self.assertEqual(sum((after-before).values()),56);self.assertEqual({role for role,corners in after-before},{'galvanized_steel'})
        self.assertEqual(c.doc['meshes'][:-2],self.old.doc['meshes'])

    def test_inward35_rigid_leaf_bothhandles_backing_notpenetrated(self):
        c,o=self.closed,self.open;r,l=parts(c);changed=set()
        for side,prs,ang,x in (('right',r,-35,8.178),('left',l,35,6.822)):
            inside=inner(c,side);self.assertIsNotNone(inside);prs=prs+[inside];a=math.radians(ang);matrix=np.array(((math.cos(a),0,math.sin(a)),(0,1,0),(-math.sin(a),0,math.cos(a))));pivot=np.array((x,0,4.27))
            for pr in prs:
                mi,pi=slots(c,pr);changed.add((mi,pi));op=o.doc['meshes'][mi]['primitives'][pi];before=expanded(c,pr,'POSITION');actual=expanded(o,op,'POSITION');np.testing.assert_allclose(actual,(before-pivot)@matrix.T+pivot,rtol=0,atol=1e-6)
                self.assertLess(float(actual[:,:,2].min()),4.1);self.assertGreater(float(actual[:,:,2].min()),3.84);np.testing.assert_array_equal(actual[:,:,1],before[:,:,1]);self.assertEqual(pr['material'],op['material'])
                for key in pr['attributes']:
                    if key.startswith('TEXCOORD'):np.testing.assert_array_equal(expanded(o,op,key),expanded(c,pr,key))
            # Actual free edge moves toward building interior (smaller glTFZ), not outwards.
            shell=prs[0];mi,pi=slots(c,shell);v=expanded(o,o.doc['meshes'][mi]['primitives'][pi],'POSITION');self.assertLess(float(v[:,:,2].min()),3.91)
        for mi,m in enumerate(c.doc['meshes']):
            for pi,pr in enumerate(m['primitives']):
                if (mi,pi) not in changed:self.assertEqual(o.doc['meshes'][mi]['primitives'][pi],pr)
        before,after=records(c),records(o);self.assertEqual(sum((before-after).values()),200);self.assertEqual(sum((after-before).values()),200)

    def test_resources_poseonly_preservation_previous94_STOP(self):
        old=self.old;c=self.closed;o=self.open
        for obj in (c,o):
            self.assertEqual(obj.doc['materials'],old.doc['materials']);self.assertEqual(obj.doc['images'],old.doc['images'])
            for im in old.doc['images']:self.assertEqual(bytes(obj.view(im['bufferView'])[0]),bytes(old.view(im['bufferView'])[0]))
            self.assertTrue(h.audit_tangent_basis(obj)['passed']);self.assertEqual(obj.stats['degenerate_triangles'],0)
        norm=copy.deepcopy(c.doc);norm['nodes']=norm['nodes'][:-2];norm['nodes'][0]['children']=norm['nodes'][0]['children'][:-2];norm['nodes'][0]['extras'].pop('door_inside95')
        for key in ('meshes','bufferViews','accessors','buffers'):norm[key]=copy.deepcopy(old.doc[key])
        self.assertEqual(norm,old.doc)
        norm=copy.deepcopy(o.doc);norm['nodes'][0]['extras'].pop('door_inward95_pose')
        for key in ('meshes','bufferViews','accessors','buffers'):norm[key]=copy.deepcopy(c.doc[key])
        self.assertEqual(norm,c.doc)
        for row in self.c['closed_models']:self.assertEqual(sha(row['path']),row['sha256'])
        for key in ('previous_delivery','previous_open_delivery'):self.assertEqual(sha(self.c[key]),self.c[key+'_sha256'])
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),self.c['STOP_sha256'])
        for path,dig in json.loads(Path(self.c['previous_delivery']).read_text())['sources'].items():self.assertEqual(sha(path),dig)


if __name__=='__main__':
    suite=unittest.TestSuite([Inward95('test_two_inside_handles_onoppositeface_sameheight_nooutsidechanges')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(Inward95)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
