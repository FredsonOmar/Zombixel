"""Focused subtraction checks for one window-crossing downpipe only."""
from pathlib import Path
from unittest.mock import patch
import copy,hashlib,json,os,runpy,sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[3];T=Path(__file__).parent;OUT=ROOT/'output/soviet-housing-video-exterior/review-65/downpipe-removal120';RED='--baseline' in sys.argv;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:h=runpy.run_path(str(T/'test_panel96.py'))['h']
finally:sys.argv=saved
rd=runpy.run_path(str(T/'build_bulb81.py'))['read'];v=runpy.run_path(str(T/'build_patch127.py'))['values']


def records(d,b,mi,pi):
    p=d['meshes'][mi]['primitives'][pi];ix=v(d,b,p['indices']).astype(int).reshape(-1,3);return {k:v(d,b,a)[ix] for k,a in p['attributes'].items()}


class DownpipeRemoval120(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=json.loads((OUT/'claim.json').read_text());cls.old,cls.ob=rd(cls.c['source_model']);cls.path=Path(cls.c['source_model']) if RED else OUT/'candidate/bloco_baixo_video_envelhecido_sem_tubo_janela.glb';cls.doc,cls.blob=rd(cls.path)
        if not RED:cls.m=json.loads((cls.path.parent/'manifest.json').read_text())

    def test_identified_pipe_and_its_brackets_absent(self):
        remaining=[]
        for c in self.c['targets']:
            center=np.array(c['center']);size=np.array(c['size']);lo=(center-size/2).astype(np.float32)-2e-6;hi=(center+size/2).astype(np.float32)+2e-6
            for mi,m in enumerate(self.doc['meshes']):
                for pi,p in enumerate(m['primitives']):
                    if self.doc['materials'][p['material']]['name']!=c['material']:continue
                    tr=records(self.doc,self.blob,mi,pi)['POSITION'];mask=((tr>=lo)&(tr<=hi)).all(axis=(1,2))
                    if mask.any():remaining.append((c['component_index'],int(mask.sum())))
        self.assertEqual(remaining,[],'Gray window-crossing pipe or its brackets still remain')

    def test_only_168_target_triangles_subtracted_all_corner_attributes_exact(self):
        plan={(p['mesh'],p['primitive']):p for p in self.c['removal_plan']};self.assertEqual(sum(len(p['remove_ids']) for p in plan.values()),168)
        for mi,m in enumerate(self.old['meshes']):
            for pi,p in enumerate(m['primitives']):
                before=records(self.old,self.ob,mi,pi);after=records(self.doc,self.blob,mi,pi);self.assertEqual(set(before),set(after));keep=np.ones(len(before['POSITION']),bool)
                if (mi,pi) in plan:keep[plan[(mi,pi)]['remove_ids']]=False
                for key in before:np.testing.assert_array_equal(before[key][keep],after[key],err_msg=str((mi,pi,key)))
        self.assertEqual(self.doc['meshes'][0],self.old['meshes'][0]);self.assertEqual(self.doc['meshes'][1],self.old['meshes'][1])

    def test_complete_unrelated_JSON_and_binary_material_images_preserved(self):
        doc=copy.deepcopy(self.doc)
        for row in self.c['removal_plan']:doc['meshes'][row['mesh']]['primitives'][row['primitive']]=copy.deepcopy(self.old['meshes'][row['mesh']]['primitives'][row['primitive']])
        doc['nodes'][0]['extras'].pop('downpipe_removal120');doc['accessors']=doc['accessors'][:len(self.old['accessors'])];doc['bufferViews']=doc['bufferViews'][:len(self.old['bufferViews'])];doc['buffers']=copy.deepcopy(self.old['buffers']);self.assertEqual(doc,self.old);self.assertEqual(self.blob[:len(self.ob)],self.ob)

    def test_other_three_pipes_and_all_their_brackets_preserved(self):
        allparts=self.old['nodes'][0]['extras']['components'];others=[c for c in allparts if c['name'] in ('downpipe','downpipe_bracket') and abs(c['center'][0]+10.65)>1.]
        self.assertEqual(len(others),18)
        for c in others:
            center=np.array(c['center']);size=np.array(c['size']);lo=(center-size/2).astype(np.float32)-2e-6;hi=(center+size/2).astype(np.float32)+2e-6;found=[]
            for mi,m in enumerate(self.doc['meshes']):
                for pi,p in enumerate(m['primitives']):
                    if self.doc['materials'][p['material']]['name']!=c['material']:continue
                    tr=records(self.doc,self.blob,mi,pi)['POSITION'];found.extend(tr[((tr>=lo)&(tr<=hi)).all(axis=(1,2))])
            self.assertEqual(len(found),28)

    def test_resource_indices_tangent_frames_no_degenerates(self):
        a=h.Audit(self.path);self.assertEqual(a.run()['errors'],[]);self.assertEqual(a.stats['degenerate_triangles'],0);self.assertTrue(h.audit_tangent_basis(a)['passed']);self.assertEqual(a.stats['triangles'],120222);self.assertEqual(len(self.doc['meshes']),137);self.assertEqual(sha(self.path),self.m['sha256'])

    def test_source_STOP_protected_models_and_saved_finishes_exact(self):
        c=self.c;self.assertEqual(sha(c['source_model']),c['source_sha256']);self.assertEqual(sha(c['source_delivery']),c['source_delivery_sha256']);self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),c['STOP_sha256'])
        for group in ['protected_models','protected_documents']:
            for path,digest in c[group].items():self.assertEqual(sha(path),digest)

    def test_output_guards(self):
        mod=runpy.run_path(str(T/'build_downpipe_removal120.py'))
        for target in [OUT/'candidate',OUT,OUT.parent/'unowned-downpipe-output']:
            with patch.dict(os.environ,{'DOWNPIPE_REMOVAL120_OUT':str(target)}):
                with self.assertRaisesRegex(RuntimeError,'Fresh owned'):mod['main']()
        self.assertFalse((OUT.parent/'unowned-downpipe-output').exists())

    def test_actual_native_captures_same_camera_and_other135_objects_exact(self):
        from PIL import Image
        caps={}
        for case,view,size in [('before','janela',[1100,1000]),('after','janela',[1100,1000]),('after','fachada',[1800,650])]:
            m=json.loads((OUT/case/('capture-'+view)/'manifest.json').read_text());caps[(case,view)]=m;self.assertEqual(sha(m['model']),m['model_sha256']);self.assertEqual(sha(m['render']),m['render_sha256']);self.assertEqual(m['imported_meshes'],137);self.assertEqual(m['imported_triangles'],120390 if case=='before' else 120222);self.assertEqual(sha(T/'render_downpipe_removal120.py'),m['adapter_sha256']);self.assertTrue(m['frame']['all_target_bounds_inside'])
            with Image.open(m['render']) as im:im.load();self.assertEqual(list(im.size),size)
        before=caps[('before','janela')];after=caps[('after','janela')]
        for key in ['camera_position','camera_rotation','target','lens','resolution','scene','material_probe','model_bounds']:self.assertEqual(before[key],after[key])
        changed={n for n in before['original_native_signatures'] if before['original_native_signatures'][n]!=after['original_native_signatures'][n]};self.assertEqual(changed,{'weathered_roof_metal','galvanized_steel'});self.assertEqual(after['original_native_signatures'],caps[('after','fachada')]['original_native_signatures'])


if __name__=='__main__':
    suite=unittest.TestSuite([DownpipeRemoval120('test_identified_pipe_and_its_brackets_absent')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(DownpipeRemoval120)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
