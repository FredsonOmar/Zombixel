"""Focused line-removal and preservation checks; no gameplay/runtime claim."""
from pathlib import Path
from unittest.mock import patch
import copy,hashlib,json,os,runpy,sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[3];T=Path(__file__).parent;OUT=ROOT/'output/soviet-housing-video-exterior/review-65/window-lines-cleanup120';RED='--baseline' in sys.argv;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:g=runpy.run_path(str(T/'test_panel96.py'))
finally:sys.argv=saved
h=g['h'];v=runpy.run_path(str(T/'build_patch127.py'))['values'];reader=runpy.run_path(str(T/'build_bulb81.py'))['read']


class WindowLines120(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=json.loads((OUT/'claim.json').read_text());cls.old,cls.oldbin=reader(cls.c['source_model']);path=Path(cls.c['source_model']) if RED else OUT/'candidate/bloco_baixo_video_envelhecido_sem_linhas.glb';cls.path=path;cls.new,cls.bin=reader(path)
        if not RED:cls.report=json.loads((path.parent/'manifest.json').read_text())

    def test_bright_offwindow_frontbevels_removed(self):
        offenders=[]
        for pi,p in enumerate(self.new['meshes'][45]['primitives']):
            if self.new['materials'][p['material']]['name'] not in self.c['return_materials']:continue
            ix=v(self.new,self.bin,p['indices']).astype(int).reshape(-1,3);pos=v(self.new,self.bin,p['attributes']['POSITION'])[ix];normal=v(self.new,self.bin,p['attributes']['NORMAL'])[ix]
            for ti,t in enumerate(pos):
                if np.ptp(t[:,0])>=.02 or t[:,2].min()<4.4968 or not (normal[ti,:,2]>.5).all():continue
                if min(abs(t[:,0]-6.92).max(),abs(t[:,0]-8.08).max())>=.012:continue
                if abs(np.cross(t[1].astype(float)-t[0],t[2].astype(float)-t[0])[2])<1e-12:continue
                lo,hi=float(t[:,1].min()),float(t[:,1].max())
                for band in self.c['window_bands']:
                    a,b=band['storey'];bottom,top=band['window']
                    if min(hi,bottom)-max(lo,a)>2e-6 or min(hi,b)-max(lo,top)>2e-6:offenders.append((pi,ti,band['floor']))
        self.assertEqual(offenders,[],'Pale vertical extensions remain beyond window opening')

    def test_only_return_mesh_and_append_only_storage_change(self):
        d=copy.deepcopy(self.new);d['meshes'][45]=copy.deepcopy(self.old['meshes'][45]);d['nodes'][0]['extras'].pop('window_line_cleanup120');d['accessors']=d['accessors'][:len(self.old['accessors'])];d['bufferViews']=d['bufferViews'][:len(self.old['bufferViews'])];d['buffers']=copy.deepcopy(self.old['buffers']);self.assertEqual(d,self.old);self.assertEqual(self.bin[:len(self.oldbin)],self.oldbin)
        for i in list(range(128,138))+[37]:self.assertEqual(self.new['meshes'][i],self.old['meshes'][i])

    def test_changed_fragments_bounded_flat_same_XY_and_adjacent_existing_finish(self):
        rows=self.report['changed_details'];self.assertGreater(len(rows),0);self.assertEqual({r['floor'] for r in rows},{1,2,3,4});self.assertEqual({r['side'] for r in rows},{0,1})
        for row in rows:
            old=np.array(row['old_positions']);new=np.array(row['new_positions']);np.testing.assert_array_equal(old[:,:2],new[:,:2]);np.testing.assert_array_equal(new[:,2],4.5);self.assertLessEqual(float(abs(new[:,2]-old[:,2]).max()),.00321);self.assertLess(float(abs(new[:,0]-self.c['vertical_edges'][row['side']]).max()),.012)
            b=self.c['window_bands'][row['floor']-1];lo,hi=new[:,1].min(),new[:,1].max();self.assertTrue(hi<=b['window'][0]+2e-6 or lo>=b['window'][1]-2e-6);name=self.new['materials'][row['material']]['name'];self.assertEqual(name,'first_window_environment103_fine_stucco' if row['floor']==1 else 'exposed_aggregate_facade')
        for p in self.new['meshes'][45]['primitives'][2:]:
            xyz=v(self.new,self.bin,p['attributes']['POSITION']);normal=v(self.new,self.bin,p['attributes']['NORMAL']);np.testing.assert_allclose(normal,np.tile([0,0,1],(len(normal),1)),atol=1e-6);self.assertTrue(np.isfinite(xyz).all());np.testing.assert_array_equal(xyz[:,2],4.5)

    def test_real_GLB_resources_indices_frames_images(self):
        a=h.Audit(self.path);report=a.run();self.assertEqual(report['errors'],[]);self.assertEqual(a.stats['degenerate_triangles'],0);self.assertTrue(h.audit_tangent_basis(a)['passed']);self.assertEqual(a.stats['triangles'],self.report['new_model_triangles']);self.assertEqual(sha(self.path),self.report['sha256']);self.assertEqual(self.new['images'],self.old['images']);self.assertEqual(self.new['materials'],self.old['materials'])

    def test_protected_sources_STOP_and_selection_exact(self):
        c=self.c;self.assertEqual(sha(c['source_model']),c['source_sha256'])
        for key in ('before_capture','source_approval','active_choice','procedural_policy','selection_registry','refinement_stop'):self.assertEqual(sha(c[key]),c[key+'_sha256'])
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),c['STOP_sha256'])
        for p,digest in c['protected_models'].items():self.assertEqual(sha(p),digest)

    def test_guard_existing_and_outside_before_any_build(self):
        mod=runpy.run_path(str(T/'build_window_lines120.py'));guard=OUT/'guard-outside';self.assertFalse(guard.exists())
        for target in (OUT/'candidate',OUT.parent/'unowned-window-line-output'):
            with patch.dict(os.environ,{'WINDOW_LINES120_OUT':str(target)}):
                with self.assertRaisesRegex(RuntimeError,'Fresh owned'):mod['main']()
        self.assertFalse((OUT.parent/'unowned-window-line-output').exists())

    def test_actual_reimport_render_same_camera_light_finish_only_return_signature_changed(self):
        from PIL import Image
        before=json.loads(Path(self.c['before_capture']).read_text());after=json.loads((OUT/'capture-janela_frente/manifest.json').read_text());self.assertEqual(after['model_sha256'],sha(self.path));self.assertEqual(after['render_sha256'],sha(after['render']));self.assertEqual(after['imported_meshes'],138);self.assertEqual(after['imported_triangles'],self.report['new_model_triangles']);self.assertTrue(after['frame']['all_target_bounds_inside'])
        for key in ('camera_position','camera_rotation','target','lens','resolution','scene','material_probe','model_bounds'):self.assertEqual(after[key],before[key])
        changed=[key for key,value in before['original_native_signatures'].items() if after['original_native_signatures'][key]!=value];self.assertEqual(changed,['primary_window_mineral_returns'])
        for record in (before,after):
            with Image.open(record['render']) as im:im.load();self.assertEqual(im.size,(1600,1200))
        self.assertEqual(sha(T/'render_window_front120.py'),before['adapter_sha256']);self.assertEqual(sha(T/'render_window_lines120.py'),after['adapter_sha256']);new=(T/'render_window_lines120.py').read_text();new=new.replace('Frontal verification of corrected window-line derivative; frozen original camera/light.','Presentation only: straight-on window120 and surrounding facade joints.',1).replace("review-65/window-lines-cleanup120'","review-65/window-front120'",1).replace("OUT/'render-claim.json'","OUT/'claim.json'");self.assertEqual(new,(T/'render_window_front120.py').read_text())


if __name__=='__main__':
    suite=unittest.TestSuite([WindowLines120('test_bright_offwindow_frontbevels_removed')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(WindowLines120)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
