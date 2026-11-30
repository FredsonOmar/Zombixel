"""Equal blue columns regression, exact exclusions, exported resources."""
from pathlib import Path
from unittest.mock import patch
import copy,hashlib,json,os,runpy,sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[3];T=Path(__file__).parent;OUT=ROOT/'output/soviet-housing-video-exterior/review-65/equal-blue-columns120';RED='--baseline' in sys.argv;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:h=runpy.run_path(str(T/'test_panel96.py'))['h']
finally:sys.argv=saved
rd=runpy.run_path(str(T/'build_bulb81.py'))['read'];v=runpy.run_path(str(T/'build_patch127.py'))['values']


def records(d,b,mi,pi):
    p=d['meshes'][mi]['primitives'][pi];ix=v(d,b,p['indices']).astype(int).reshape(-1,3);return {k:v(d,b,a)[ix] for k,a in p['attributes'].items()}


class EqualBlueColumns120(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=json.loads((OUT/'claim.json').read_text());cls.old,cls.ob=rd(cls.c['source_model']);cls.path=Path(cls.c['source_model']) if RED else OUT/'candidate/bloco_baixo_video_envelhecido_colunas_iguais.glb';cls.doc,cls.blob=rd(cls.path)
        if not RED:cls.m=json.loads((cls.path.parent/'manifest.json').read_text())

    def test_left_and_right_front_width_and_symmetric_position(self):
        groups={g['side']:g for g in self.c['groups'] if g['kind']=='front'};points={side:records(self.doc,self.blob,g['mesh'],g['primitive'])['POSITION'][g['triangles']].reshape(-1,3) for side,g in groups.items()};widths={s:float(p[:,0].max()-p[:,0].min()) for s,p in points.items()};self.assertAlmostEqual(widths['left'],widths['right'],delta=1.2e-6,msg='Blue columns still have different widths');self.assertAlmostEqual(widths['right'],.62,delta=1.2e-6);self.assertAlmostEqual(float(points['left'][:,0].min()+points['right'][:,0].max()),15.,delta=1.2e-6);self.assertAlmostEqual(float(points['left'][:,0].max()+points['right'][:,0].min()),15.,delta=1.2e-6)

    def test_front_return_rail_geometric_mirror_and_same_height_depth(self):
        for kind in ['front','return','rail']:
            groups={g['side']:g for g in self.c['groups'] if g['kind']==kind};points={side:np.unique(records(self.doc,self.blob,g['mesh'],g['primitive'])['POSITION'][g['triangles']].reshape(-1,3),axis=0).astype(float) for side,g in groups.items()};left=points['left'];expected=left.copy();expected[:,0]=15-expected[:,0];actual=points['right'];self.assertEqual(len(actual),len(expected));dist=np.linalg.norm(expected[:,None,:]-actual[None,:,:],axis=2);self.assertLessEqual(float(dist.min(axis=1).max()),1.2e-6);self.assertLessEqual(float(dist.min(axis=0).max()),1.2e-6);np.testing.assert_array_equal(np.unique(left[:,1:3],axis=0),np.unique(actual[:,1:3],axis=0));self.assertLessEqual(actual[:,0].max(),9.11);self.assertGreaterEqual(actual[:,0].min(),8.46-1e-6)

    def test_only84_right_triangles_X_change_all_other_attributes_exact(self):
        selected={}
        for g in self.c['groups']:
            if g['side']=='right':selected.setdefault((g['mesh'],g['primitive']),[]).extend(g['triangles'])
        changed=0
        for mi,m in enumerate(self.old['meshes']):
            for pi,p in enumerate(m['primitives']):
                before=records(self.old,self.ob,mi,pi);after=records(self.doc,self.blob,mi,pi);ids=selected.get((mi,pi),[]);keep=np.ones(len(before['POSITION']),bool);keep[ids]=False
                for key in before:
                    if key=='POSITION':
                        np.testing.assert_array_equal(before[key][keep],after[key][keep]);np.testing.assert_array_equal(before[key][:,:,1:],after[key][:,:,1:])
                    else:np.testing.assert_array_equal(before[key],after[key])
                if ids:
                    different=(before['POSITION'][ids,:,0]!=after['POSITION'][ids,:,0]).any(axis=1);self.assertTrue(different.all());changed+=len(ids)
        self.assertEqual(changed,84)

    def test_no_unrelated_JSON_or_original_BIN_changed(self):
        norm=copy.deepcopy(self.doc)
        for mi,pi in {(g['mesh'],g['primitive']) for g in self.c['groups'] if g['side']=='right'}:norm['meshes'][mi]['primitives'][pi]=copy.deepcopy(self.old['meshes'][mi]['primitives'][pi])
        norm['nodes'][0]['extras'].pop('equal_blue_columns120');norm['accessors']=norm['accessors'][:len(self.old['accessors'])];norm['bufferViews']=norm['bufferViews'][:len(self.old['bufferViews'])];norm['buffers']=copy.deepcopy(self.old['buffers']);self.assertEqual(norm,self.old);self.assertEqual(self.blob[:len(self.ob)],self.ob)

    def test_resource_indices_and_tangent_basis_pass(self):
        a=h.Audit(self.path);self.assertEqual(a.run()['errors'],[]);self.assertEqual(a.stats['degenerate_triangles'],0);self.assertTrue(h.audit_tangent_basis(a)['passed']);self.assertEqual(a.stats['triangles'],104722);self.assertEqual(len(self.doc['meshes']),134);self.assertEqual(sha(self.path),self.m['sha256']);self.assertFalse(any(m['name'] in ['panel_joint','primary_horizontal_panel_sealant','primary_vertical_panel_sealant'] for m in self.doc['meshes']))

    def test_sources_protected_models_STOP_and_saved_variants_exact(self):
        c=self.c;self.assertEqual(sha(c['source_model']),c['source_sha256']);self.assertEqual(sha(c['source_manifest']),c['source_manifest_sha256']);self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),c['STOP_sha256'])
        for group in ['protected_models','protected_documents']:
            for path,digest in c[group].items():self.assertEqual(sha(path),digest)

    def test_fresh_output_guards(self):
        mod=runpy.run_path(str(T/'build_equal_blue_columns120.py'))
        for target in [OUT/'candidate',OUT,OUT.parent/'unowned-bluecolumns-output']:
            with patch.dict(os.environ,{'EQUAL_BLUE_COLUMNS120_OUT':str(target)}):
                with self.assertRaisesRegex(RuntimeError,'Fresh owned'):mod['main']()
        self.assertFalse((OUT.parent/'unowned-bluecolumns-output').exists())

    def test_native_captures_same_camera_and_132_other_objects_exact(self):
        from PIL import Image
        caps={}
        for case,view,size in [('before','colunas',[1280,1100]),('after','colunas',[1280,1100]),('after','fachada',[1800,650])]:
            m=json.loads((OUT/case/('capture-'+view)/'manifest.json').read_text());caps[(case,view)]=m;self.assertEqual(sha(m['model']),m['model_sha256']);self.assertEqual(sha(m['render']),m['render_sha256']);self.assertEqual(sha(T/'render_equal_blue_columns120.py'),m['adapter_sha256']);self.assertEqual(m['imported_meshes'],134);self.assertEqual(m['imported_triangles'],104722);self.assertTrue(m['frame']['all_target_bounds_inside'])
            with Image.open(m['render']) as im:im.load();self.assertEqual(list(im.size),size)
        before=caps[('before','colunas')];after=caps[('after','colunas')]
        for key in ['camera_position','camera_rotation','target','lens','resolution','scene','material_probe','model_bounds']:self.assertEqual(before[key],after[key])
        changed={n for n in before['original_native_signatures'] if before['original_native_signatures'][n]!=after['original_native_signatures'][n]};self.assertEqual(changed,{'blue_green_entrance_metal','galvanized_steel'});self.assertEqual(after['original_native_signatures'],caps[('after','fachada')]['original_native_signatures'])


if __name__=='__main__':
    suite=unittest.TestSuite([EqualBlueColumns120('test_left_and_right_front_width_and_symmetric_position')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(EqualBlueColumns120)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
