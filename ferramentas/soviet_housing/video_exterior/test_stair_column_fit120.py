"""Step-to-column fit regression and exact preservation checks."""
from pathlib import Path
from unittest.mock import patch
import copy,hashlib,json,os,runpy,sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[3];T=Path(__file__).parent;OUT=ROOT/'output/soviet-housing-video-exterior/review-65/stair-column-fit120';RED='--baseline' in sys.argv;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:h=runpy.run_path(str(T/'test_panel96.py'))['h']
finally:sys.argv=saved
rd=runpy.run_path(str(T/'build_bulb81.py'))['read'];v=runpy.run_path(str(T/'build_patch127.py'))['values']


def records(d,b,mi,pi):
    p=d['meshes'][mi]['primitives'][pi];ix=v(d,b,p['indices']).astype(int).reshape(-1,3);return {k:v(d,b,a)[ix] for k,a in p['attributes'].items()}


class StairColumnFit120(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=json.loads((OUT/'claim.json').read_text());cls.old,cls.ob=rd(cls.c['source_model']);cls.path=Path(cls.c['source_model']) if RED else OUT/'candidate/bloco_baixo_video_envelhecido_escada_ajustada.glb';cls.doc,cls.blob=rd(cls.path)
        if not RED:cls.m=json.loads((cls.path.parent/'manifest.json').read_text())

    def test_all_three_treads_fit_between_actual_column_support_planes(self):
        left,right=self.c['column_front_groups'];lp=records(self.doc,self.blob,left['mesh'],left['primitive'])['POSITION'][left['triangles']];rp=records(self.doc,self.blob,right['mesh'],right['primitive'])['POSITION'][right['triangles']];lo=float(lp[:,:,0].max());hi=float(rp[:,:,0].min());self.assertAlmostEqual(hi-lo,1.92,delta=1.2e-6)
        for g in self.c['steps']:
            t=records(self.doc,self.blob,g['mesh'],g['primitive'])['POSITION'][g['triangles']];self.assertGreaterEqual(float(t[:,:,0].min()),lo-1e-6,'Step still cuts across left blue column');self.assertLessEqual(float(t[:,:,0].max()),hi+1e-6,'Step still cuts across right blue column');self.assertEqual(float(t[:,:,0].min()),lo);self.assertEqual(float(t[:,:,0].max()),hi)

    def test_no_middle_tread_solid_interior_overlap_with_either_column(self):
        g=next(g for g in self.c['steps'] if g['name']=='step_middle');t=records(self.doc,self.blob,g['mesh'],g['primitive'])['POSITION'][g['triangles']];tlo=t.min(axis=(0,1));thi=t.max(axis=(0,1))
        for col in self.c['column_front_groups']:
            p=records(self.doc,self.blob,col['mesh'],col['primitive'])['POSITION'][col['triangles']];overlap=np.minimum(thi,p.max(axis=(0,1)))-np.maximum(tlo,p.min(axis=(0,1)));self.assertFalse(bool((overlap>1e-7).all()),'Middle step still penetrates blue panel');self.assertEqual(float(overlap[0]),0.)

    def test_only84_selected_step_triangles_POSITION_X_change(self):
        selected={}
        for g in self.c['steps']:selected.setdefault((g['mesh'],g['primitive']),[]).extend(g['triangles'])
        count=0
        for mi,m in enumerate(self.old['meshes']):
            for pi,p in enumerate(m['primitives']):
                before=records(self.old,self.ob,mi,pi);after=records(self.doc,self.blob,mi,pi);ids=selected.get((mi,pi),[]);keep=np.ones(len(before['POSITION']),bool);keep[ids]=False
                for key in before:
                    if key=='POSITION':np.testing.assert_array_equal(before[key][keep],after[key][keep]);np.testing.assert_array_equal(before[key][:,:,1:],after[key][:,:,1:])
                    else:np.testing.assert_array_equal(before[key],after[key])
                if ids:self.assertTrue((before['POSITION'][ids,:,0]!=after['POSITION'][ids,:,0]).any(axis=1).all());count+=len(ids)
        self.assertEqual(count,84)

    def test_columns_door_roof_and_every_other_JSON_exact_old_BIN_prefix_retained(self):
        d=copy.deepcopy(self.doc)
        for mi,pi in {(g['mesh'],g['primitive']) for g in self.c['steps']}:d['meshes'][mi]['primitives'][pi]=copy.deepcopy(self.old['meshes'][mi]['primitives'][pi])
        d['nodes'][0]['extras'].pop('stair_column_fit120');d['accessors']=d['accessors'][:len(self.old['accessors'])];d['bufferViews']=d['bufferViews'][:len(self.old['bufferViews'])];d['buffers']=copy.deepcopy(self.old['buffers']);self.assertEqual(d,self.old);self.assertEqual(self.blob[:len(self.ob)],self.ob)
        for col in self.c['column_front_groups']:self.assertEqual(self.doc['meshes'][col['mesh']],self.old['meshes'][col['mesh']])

    def test_resource_integrity_normals_tangents_no_degenerate_geometry(self):
        a=h.Audit(self.path);self.assertEqual(a.run()['errors'],[]);self.assertEqual(a.stats['degenerate_triangles'],0);self.assertTrue(h.audit_tangent_basis(a)['passed']);self.assertEqual(a.stats['triangles'],104722);self.assertEqual(len(self.doc['meshes']),134);self.assertEqual(sha(self.path),self.m['sha256'])

    def test_saved_finishes_sources_STOP_and_protected_models_preserved(self):
        c=self.c;self.assertEqual(sha(c['source_model']),c['source_sha256']);self.assertEqual(sha(c['source_delivery']),c['source_delivery_sha256']);self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),c['STOP_sha256'])
        for group in ['protected_models','protected_documents']:
            for path,digest in c[group].items():self.assertEqual(sha(path),digest)

    def test_existing_or_foreign_output_rejected(self):
        mod=runpy.run_path(str(T/'build_stair_column_fit120.py'))
        for target in [OUT/'candidate',OUT,OUT.parent/'unowned-staircolumn-output']:
            with patch.dict(os.environ,{'STAIR_COLUMN_FIT120_OUT':str(target)}):
                with self.assertRaisesRegex(RuntimeError,'Fresh owned'):mod['main']()
        self.assertFalse((OUT.parent/'unowned-staircolumn-output').exists())

    def test_native_front_and_oblique_views_columns_and_other133_objects_exact(self):
        from PIL import Image
        source=json.loads((ROOT/'output/soviet-housing-video-exterior/review-65/equal-blue-columns120/after/capture-colunas/manifest.json').read_text());caps=[]
        for view,size in [('colunas',[1280,1100]),('encontro',[1200,850])]:
            m=json.loads((OUT/'after'/('capture-'+view)/'manifest.json').read_text());caps.append(m);self.assertEqual(sha(m['model']),self.m['sha256']);self.assertEqual(sha(m['render']),m['render_sha256']);self.assertEqual(sha(T/'render_stair_column_fit120.py'),m['adapter_sha256']);self.assertEqual(m['imported_meshes'],134);self.assertEqual(m['imported_triangles'],104722);self.assertTrue(m['frame']['all_target_bounds_inside']);changed=[n for n in source['original_native_signatures'] if source['original_native_signatures'][n]!=m['original_native_signatures'][n]];self.assertEqual(changed,['exposed_concrete']);self.assertEqual(m['material_probe'],source['material_probe'])
            with Image.open(m['render']) as im:im.load();self.assertEqual(list(im.size),size)
            if view=='colunas':
                for key in ['camera_position','camera_rotation','target','lens','resolution','scene','model_bounds']:self.assertEqual(m[key],source[key])
        self.assertEqual(caps[0]['original_native_signatures'],caps[1]['original_native_signatures'])


if __name__=='__main__':
    suite=unittest.TestSuite([StairColumnFit120('test_all_three_treads_fit_between_actual_column_support_planes')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(StairColumnFit120)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
