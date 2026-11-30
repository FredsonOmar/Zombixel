"""Focused cosmetic-band subtraction and unchanged geometry/resource QA."""
from pathlib import Path
from collections import Counter
from unittest.mock import patch
import copy,hashlib,json,os,runpy,sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[3];T=Path(__file__).parent;OUT=ROOT/'output/soviet-housing-video-exterior/review-65/plinth-removal120/full-base';RED='--baseline' in sys.argv;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:h=runpy.run_path(str(T/'test_panel96.py'))['h']
finally:sys.argv=saved
rd=runpy.run_path(str(T/'build_bulb81.py'))['read'];v=runpy.run_path(str(T/'build_patch127.py'))['values']


def corner_records(doc,blob,mi,pi):
    p=doc['meshes'][mi]['primitives'][pi];ix=v(doc,blob,p['indices']).astype(int).reshape(-1,3);return {k:v(doc,blob,a)[ix] for k,a in p['attributes'].items()}


class PlinthRemoval120(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=json.loads((OUT/'claim.json').read_text());cls.old,cls.ob=rd(cls.c['source_model']);cls.path=Path(cls.c['source_model']) if RED else OUT/'candidate/bloco_baixo_video_envelhecido_sem_faixa.glb';cls.new,cls.bin=rd(cls.path)
        if not RED:cls.report=json.loads((cls.path.parent/'manifest.json').read_text())

    def test_no_salmon_cosmetic_band_triangles_above_foundation(self):
        residual=[]
        for mi,m in enumerate(self.new['meshes']):
            for pi,p in enumerate(m['primitives']):
                name=self.new['materials'][p['material']]['name']
                if name not in ['painted_red_plinth','primary_front_faded_rose_plinth']:continue
                a=corner_records(self.new,self.bin,mi,pi)['POSITION'];residual.extend([(name,int(ti)) for ti in range(len(a))])
        self.assertEqual(residual,[],'Cosmetic salmon band still covers lower plasterwall')

    def test_exact_subtraction_no_other_triangle_or_attribute_changes(self):
        plans={(row['mesh'],row['primitive']):row for row in self.c['removal_plan']};drop=self.c['removed_mesh_index'];self.assertEqual(len(self.new['meshes']),137);self.assertEqual(self.report['removed_triangles'],776)
        for mi,mesh in enumerate(self.old['meshes']):
            if mi==drop:continue
            ni=mi if mi<drop else mi-1
            for pi,p in enumerate(mesh['primitives']):
                old=corner_records(self.old,self.ob,mi,pi);new=corner_records(self.new,self.bin,ni,pi);self.assertEqual(set(old)|({'TEXCOORD_1'} if mi==0 else set()),set(new));keep=np.ones(len(old['POSITION']),bool)
                if (mi,pi) in plans:keep[plans[(mi,pi)]['removed_triangle_ids']]=False
                for key in old:np.testing.assert_array_equal(old[key][keep]*(.5 if mi==0 and key=='TEXCOORD_0' else 1),new[key],err_msg=str((mi,pi,key)))
        self.assertEqual(self.new['meshes'][1],self.old['meshes'][1]);self.assertEqual(self.new['meshes'][45],self.old['meshes'][45]);self.assertEqual(self.new['meshes'][50],self.old['meshes'][51])

    def test_no_unrelated_JSON_images_materials_or_old_binary_changes(self):
        d=copy.deepcopy(self.new);d['meshes'].insert(46,copy.deepcopy(self.old['meshes'][46]))
        for row in self.c['removal_plan']:d['meshes'][row['mesh']]['primitives'][row['primitive']]=copy.deepcopy(self.old['meshes'][row['mesh']]['primitives'][row['primitive']])
        for ni,node in enumerate(d['nodes']):
            old=self.old['nodes'][ni]
            if 'mesh' in old:node['mesh']=old['mesh']
        d['nodes'][0]['extras'].pop('plinth_removal120');d['accessors']=d['accessors'][:len(self.old['accessors'])];d['bufferViews']=d['bufferViews'][:len(self.old['bufferViews'])];d['buffers']=copy.deepcopy(self.old['buffers']);self.assertEqual(d,self.old);self.assertEqual(self.bin[:len(self.ob)],self.ob)

    def test_foundation_remains_and_real_plaster_beneath_removed_front_and_gable_faces(self):
        a=corner_records(self.new,self.bin,0,0);self.assertEqual(len(a['POSITION']),28);self.assertLessEqual(float(a['POSITION'][:,:,1].max()),.550001);self.assertEqual(float(a['POSITION'][:,:,1].min()),0.);self.assertEqual(self.new['meshes'][0]['primitives'][0]['material'],0)
        positions=a['POSITION'];normals=a['NORMAL'];side=np.abs(normals[:,:,0])>.45;u=np.where(side,np.where(positions[:,:,0]<0,54.,63.)+positions[:,:,2]+4.5,positions[:,:,0]+27.)/72.;expected=np.stack((u,(16.1-positions[:,:,1].astype(float))/16.1),axis=2);np.testing.assert_allclose(a['TEXCOORD_1'],expected,atol=8e-8,rtol=0)
        wall=[]
        for pi,p in enumerate(self.new['meshes'][1]['primitives']):wall.append(corner_records(self.new,self.bin,1,pi))
        wt=np.concatenate([x['POSITION'] for x in wall]).astype(float);wn=np.concatenate([x['NORMAL'] for x in wall]).astype(float);witnesses=0
        for row in self.c['removal_plan']:
            if row['mesh']==10:continue
            old=corner_records(self.old,self.ob,row['mesh'],row['primitive']);tt=old['POSITION'][row['removed_triangle_ids']].astype(float);nn=old['NORMAL'][row['removed_triangle_ids']].astype(float)
            for axis,sign,plane,axes in [(2,1,4.5305,[0,1]),(0,1,27.0245,[2,1]),(0,-1,-27.0245,[2,1])]:
                select=(abs(tt[:,:,axis]-plane)<2e-5).all(axis=1)&(nn[:,:,axis]*sign>.9999).all(axis=1);pool=(wn[:,:,axis]*sign>.9999).all(axis=1)&(abs(wt[:,:,axis]-(4.5 if axis==2 else sign*27))<1e-5).all(axis=1);surface=wt[pool][:,:,axes]
                for tri in tt[select]:
                    point=tri.mean(axis=0)[axes];small=surface[(surface[:,:,0].min(axis=1)<=point[0]+1e-6)&(surface[:,:,0].max(axis=1)>=point[0]-1e-6)&(surface[:,:,1].min(axis=1)<=point[1]+1e-6)&(surface[:,:,1].max(axis=1)>=point[1]-1e-6)];covered=False
                    for st in small:
                        matrix=np.column_stack((st,np.ones(3)))
                        if abs(np.linalg.det(matrix))<1e-12:continue
                        bary=np.array([*point,1])@np.linalg.inv(matrix)
                        if min(bary)>=-2e-5:covered=True;break
                    self.assertTrue(covered,'No existing plaster below removed face '+repr((axis,point.tolist())));witnesses+=1
        self.assertGreater(witnesses,30)

    def test_real_GLB_resource_frames_and_indices(self):
        a=h.Audit(self.path);self.assertEqual(a.run()['errors'],[]);self.assertEqual(a.stats['degenerate_triangles'],0);self.assertTrue(h.audit_tangent_basis(a)['passed']);self.assertEqual(a.stats['triangles'],120390);self.assertEqual(sha(self.path),self.report['sha256'])

    def test_source_saved_finishes_protected_models_STOP_preserved(self):
        c=self.c;self.assertEqual(sha(c['source_model']),c['source_sha256']);self.assertEqual(sha(c['source_receipt']),c['source_receipt_sha256']);self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),c['STOP_sha256'])
        for group in ['protected_models','protected_documents']:
            for path,digest in c[group].items():self.assertEqual(sha(path),digest)

    def test_output_guards_before_build(self):
        mod=runpy.run_path(str(T/'build_plinth_removal120.py'))
        for target in [OUT/'candidate',OUT,OUT.parent/'unowned-plinth-output']:
            with patch.dict(os.environ,{'PLINTH_REMOVAL120_OUT':str(target)}):
                with self.assertRaisesRegex(RuntimeError,'Fresh owned'):mod['main']()
        self.assertFalse((OUT.parent/'unowned-plinth-output').exists())

    def test_final_native_import_captures_and_unrelated_objects(self):
        from PIL import Image
        receipt=json.loads(Path(self.c['source_receipt']).read_text());source=json.loads(Path(receipt['captures']['after/fachada']['manifest']).read_text());images=[]
        for view,size in [('entrada',[1600,800]),('fachada',[1800,650])]:
            m=json.loads((OUT/'after'/('capture-'+view)/'manifest.json').read_text());images.append(m);self.assertEqual(sha(m['model']),self.report['sha256']);self.assertEqual(sha(m['render']),m['render_sha256']);self.assertEqual(sha(T/'render_plinth_removal120.py'),m['adapter_sha256']);self.assertEqual(m['imported_meshes'],137);self.assertEqual(m['imported_triangles'],120390);self.assertTrue(m['frame']['all_target_bounds_inside']);self.assertEqual(m['material_probe'],source['material_probe']);self.assertEqual(set(source['original_native_signatures'])-set(m['original_native_signatures']),{'primary_front_faded_rose_plinth'});changed=[n for n in m['original_native_signatures'] if m['original_native_signatures'][n]!=source['original_native_signatures'][n]];self.assertEqual(set(changed),{'painted_red_plinth','primary_horizontal_panel_sealant'})
            with Image.open(m['render']) as im:im.load();self.assertEqual(list(im.size),size)
            if view=='fachada':
                for key in ['camera_position','camera_rotation','target','lens','resolution','scene','model_bounds']:self.assertEqual(m[key],source[key])
        self.assertEqual(images[0]['original_native_signatures'],images[1]['original_native_signatures'])


if __name__=='__main__':
    suite=unittest.TestSuite([PlinthRemoval120('test_no_salmon_cosmetic_band_triangles_above_foundation')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(PlinthRemoval120)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
