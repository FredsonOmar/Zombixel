"""Open94 inspection checks: rigid pose only, all other closed94corners retained."""
from pathlib import Path
import copy,hashlib,json,math,runpy,sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/door-frame94/open-inspection';RED='--baseline' in sys.argv
p=runpy.run_path(str(Path(__file__).with_name('test_fidelity65.py')),run_name='open94_tests');h=p['h'];records=p['records'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
q=runpy.run_path(str(Path(__file__).with_name('test_fit91.py')),run_name='open94_parts');parts=q['parts'];expanded=q['expanded']


class Open94(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=json.loads((OUT/'claim.json').read_text());cls.old=h.Audit(Path(cls.c['source']['path']));cls.new=h.Audit(Path(cls.c['source']['path']) if RED else OUT/'candidate'/Path(cls.c['source']['path']).name)
        for obj in (cls.old,cls.new):
            result=obj.run()
            if result['errors']:raise AssertionError(result['errors'])

    def test_both_leaves_open75_rigid_with_handle(self):
        old,new=self.old,self.new;r,l=parts(old)

        # Pull slot determined from old document, not a post-rotation spatial selector.
        rightslots=[]
        for pr in r:
            rightslots.append(next((mi,pi) for mi,m in enumerate(old.doc['meshes']) for pi,v in enumerate(m['primitives']) if v is pr))
        leftmi=next(i for i,m in enumerate(old.doc['meshes']) if m['name']=='primary_left_mirrored_door90')
        for slots,ang,x in ((rightslots,75,8.178),([(leftmi,i) for i in range(3)],-75,6.822)):
            a=math.radians(ang);matrix=np.array(((math.cos(a),0,math.sin(a)),(0,1,0),(-math.sin(a),0,math.cos(a))));pivot=np.array((x,0,4.27))
            for mi,pi in slots:
                src=old.doc['meshes'][mi]['primitives'][pi];dst=new.doc['meshes'][mi]['primitives'][pi]
                before=expanded(old,src,'POSITION');expected=(before-pivot)@matrix.T+pivot;actual=expanded(new,dst,'POSITION');np.testing.assert_allclose(actual,expected,rtol=0,atol=1e-6)
                self.assertGreater(float(actual[:,:,2].max()),4.7);np.testing.assert_array_equal(actual[:,:,1],before[:,:,1])
                for uv in (key for key in src['attributes'] if key.startswith('TEXCOORD')):np.testing.assert_array_equal(expanded(new,dst,uv),expanded(old,src,uv))
                np.testing.assert_allclose(expanded(new,dst,'NORMAL'),expanded(old,src,'NORMAL')@matrix.T,rtol=0,atol=1e-6);self.assertEqual(src['material'],dst['material'])
        self.assertTrue(h.audit_tangent_basis(new)['passed']);self.assertEqual(new.stats['degenerate_triangles'],0)

    def test_only144pose_triangles_all_other_closed94_geometry_materials_exact(self):
        old,new=self.old,self.new;before,after=records(old),records(new);removed,added=before-after,after-before;self.assertEqual(sum(removed.values()),144);self.assertEqual(sum(added.values()),144);self.assertEqual(after-added,before-removed)
        r,l=parts(old);changed={id(pr) for pr in r+l}
        for mi,m in enumerate(old.doc['meshes']):
            for pi,pr in enumerate(m['primitives']):
                if id(pr) not in changed:self.assertEqual(new.doc['meshes'][mi]['primitives'][pi],pr)
        self.assertEqual(new.doc['materials'],old.doc['materials']);self.assertEqual(new.doc['images'],old.doc['images'])
        for im in old.doc['images']:self.assertEqual(bytes(new.view(im['bufferView'])[0]),bytes(old.view(im['bufferView'])[0]))
        norm=copy.deepcopy(new.doc);norm['nodes'][0]['extras'].pop('open94_inspection')
        for key in ('meshes','bufferViews','accessors','buffers'):norm[key]=copy.deepcopy(old.doc[key])
        self.assertEqual(norm,old.doc)

    def test_closed94_sources_STOP_protected_unchanged(self):
        c=self.c
        for row in c['closed_models']:self.assertEqual(sha(row['path']),row['sha256'])
        receipt=OUT.parent/'delivery94.json';self.assertEqual(sha(receipt),c['delivery94_sha256'])
        for path,dig in json.loads(receipt.read_text())['sources'].items():self.assertEqual(sha(path),dig)
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),c['STOP_sha256'])
        canonical=json.loads((OUT.parents[2]/'review-64/final-review-64.json').read_text())
        for row in canonical['records']:self.assertEqual(sha(row['model']),row['model_sha256'])
        for path,dig in canonical['protected_models'].items():self.assertEqual(sha(path),dig)


if __name__=='__main__':
    suite=unittest.TestSuite([Open94('test_both_leaves_open75_rigid_with_handle')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(Open94)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
