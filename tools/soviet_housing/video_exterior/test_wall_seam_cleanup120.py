"""Regression for remaining gray joint strips and non-aperture wall seams."""
from pathlib import Path
from unittest.mock import patch
import copy,hashlib,json,os,runpy,sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[3];T=Path(__file__).parent;OUT=ROOT/'output/soviet-housing-video-exterior/review-65/wall-seam-cleanup120';RED='--baseline' in sys.argv;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:h=runpy.run_path(str(T/'test_panel96.py'))['h']
finally:sys.argv=saved
rd=runpy.run_path(str(T/'build_bulb81.py'))['read'];v=runpy.run_path(str(T/'build_patch127.py'))['values']


def records(d,b,mi,pi):
    p=d['meshes'][mi]['primitives'][pi];ix=v(d,b,p['indices']).astype(int).reshape(-1,3);return {k:v(d,b,a)[ix] for k,a in p['attributes'].items()}


class WallSeamCleanup120(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=json.loads((OUT/'claim.json').read_text());cls.old,cls.ob=rd(cls.c['source_model']);cls.path=Path(cls.c['source_model']) if RED else OUT/'candidate/bloco_baixo_video_envelhecido_sem_linhas_fachada.glb';cls.doc,cls.blob=rd(cls.path)
        if not RED:cls.m=json.loads((cls.path.parent/'manifest.json').read_text())

    def test_gray_joint_strips_absent_and_foundation_contact_front_is_flat(self):
        bad=[m['name'] for m in self.doc['meshes'] if m['name'] in ['panel_joint','primary_horizontal_panel_sealant','primary_vertical_panel_sealant']];self.assertEqual(bad,[],'Remaining gray wall grid was not removed')
        a=records(self.doc,self.blob,0,0);tr=a['POSITION'];nm=a['NORMAL'];region=(tr[:,:,1].max(axis=1)>.54)&(nm[:,:,2]>.5).all(axis=1)&(tr[:,:,2].min(axis=1)>4.4968);self.assertTrue(region.any());np.testing.assert_array_equal(tr[region,:,2],4.5)

    def test_bounded_wall_change_and_every_unchanged_corner_exact(self):
        plans={(p['mesh'],p['primitive']):p for p in self.c['repair_plan']};drop=set(self.c['removed_meshes']);count=0
        for mi,m in enumerate(self.old['meshes']):
            if mi in drop:continue
            ni=mi-sum(i<mi for i in drop)
            for pi,p in enumerate(m['primitives']):
                before=records(self.old,self.ob,mi,pi);after=records(self.doc,self.blob,ni,pi);keep=np.ones(len(before['POSITION']),bool);row=plans.get((mi,pi))
                if row:
                    for rawsign,ids in row['flatten_triangle_ids_by_sign'].items():
                        s=int(rawsign);keep[ids]=False;count+=len(ids);old=before['POSITION'][ids];new=after['POSITION'][ids];np.testing.assert_array_equal(old[:,:,:2],new[:,:,:2]);self.assertLessEqual(float(abs(old[:,:,2]-new[:,:,2]).max()),.00321);np.testing.assert_array_equal(new[:,:,2],s*4.5);np.testing.assert_array_equal(after['NORMAL'][ids],np.broadcast_to([0,0,s],new.shape));np.testing.assert_array_equal(after['TANGENT'][ids],np.broadcast_to([1,0,0,s],(len(ids),3,4)));x=new[:,:,0].astype(float);y=new[:,:,1].astype(float)
                        for key,expected in [('TEXCOORD_0',np.stack((x/2,y/2),axis=2)),('TEXCOORD_1',np.stack(((x+27)/72,(16.1-y)/16.1),axis=2))]:np.testing.assert_array_equal(after[key][ids],expected.astype('<f4'))
                        if 'TEXCOORD_2' in after:np.testing.assert_array_equal(after['TEXCOORD_2'][ids],np.stack(((x-6)/3,(5.95-y)/2.7),axis=2).astype('<f4'))
                for key in before:np.testing.assert_array_equal(before[key][keep],after[key][keep],err_msg=str((mi,pi,key)))
        self.assertEqual(count,2918)

    def test_all_unrelated_JSON_material_images_and_binary_preserved(self):
        doc=copy.deepcopy(self.doc)
        for mi in sorted(self.c['removed_meshes']):doc['meshes'].insert(mi,copy.deepcopy(self.old['meshes'][mi]))
        for row in self.c['repair_plan']:doc['meshes'][row['mesh']]['primitives'][row['primitive']]=copy.deepcopy(self.old['meshes'][row['mesh']]['primitives'][row['primitive']])
        for ni,node in enumerate(doc['nodes']):
            if 'mesh' in self.old['nodes'][ni]:node['mesh']=self.old['nodes'][ni]['mesh']
        doc['nodes'][0]['extras'].pop('wall_seam_cleanup120');doc['accessors']=doc['accessors'][:len(self.old['accessors'])];doc['bufferViews']=doc['bufferViews'][:len(self.old['bufferViews'])];doc['buffers']=copy.deepcopy(self.old['buffers']);self.assertEqual(doc,self.old);self.assertEqual(self.blob[:len(self.ob)],self.ob)

    def test_every_window_frame_sill_glass_and_accepted_return_mesh_exact(self):
        for mi,m in enumerate(self.old['meshes']):
            if any(k in m['name'] for k in ['window','glazing','door','entrance','canopy']):
                if mi in self.c['removed_meshes']:continue
                ni=mi-sum(i<mi for i in self.c['removed_meshes']);self.assertEqual(self.doc['meshes'][ni],m)

    def test_real_resource_integrity_frames_and_count(self):
        a=h.Audit(self.path);self.assertEqual(a.run()['errors'],[]);self.assertEqual(a.stats['degenerate_triangles'],0);self.assertTrue(h.audit_tangent_basis(a)['passed']);self.assertEqual(a.stats['triangles'],104722);self.assertEqual(len(self.doc['meshes']),134);self.assertEqual(sha(self.path),self.m['sha256'])

    def test_saved_finishes_protected_models_and_STOP_preserved(self):
        c=self.c;self.assertEqual(sha(c['source_model']),c['source_sha256']);self.assertEqual(sha(c['source_delivery']),c['source_delivery_sha256']);self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),c['STOP_sha256'])
        for group in ['protected_models','protected_documents']:
            for path,digest in c[group].items():self.assertEqual(sha(path),digest)

    def test_fresh_output_guards(self):
        mod=runpy.run_path(str(T/'build_wall_seam_cleanup120.py'))
        for target in [OUT/'candidate',OUT,OUT.parent/'unowned-wallseam-output']:
            with patch.dict(os.environ,{'WALL_SEAM120_OUT':str(target)}):
                with self.assertRaisesRegex(RuntimeError,'Fresh owned'):mod['main']()
        self.assertFalse((OUT.parent/'unowned-wallseam-output').exists())


if __name__=='__main__':
    suite=unittest.TestSuite([WallSeamCleanup120('test_gray_joint_strips_absent_and_foundation_contact_front_is_flat')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(WallSeamCleanup120)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
