"""Bulk jamb-extension QA, resources and exact excluded-assembly preservation."""
from pathlib import Path
from collections import Counter
from unittest.mock import patch
import copy,hashlib,json,os,runpy,sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[3];T=Path(__file__).parent;OUT=ROOT/'output/soviet-housing-video-exterior/review-65/window-lines-all120';RED='--baseline' in sys.argv;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:h=runpy.run_path(str(T/'test_panel96.py'))['h']
finally:sys.argv=saved
rd=runpy.run_path(str(T/'build_bulb81.py'))['read'];v=runpy.run_path(str(T/'build_patch127.py'))['values']


def triangles(doc,blob):
    p=doc['meshes'][1]['primitives'][0];ids=v(doc,blob,p['indices']).astype(int).reshape(-1,3);a={k:v(doc,blob,i)[ids] for k,i in p['attributes'].items()};return a


class AllWindowLines(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=json.loads((OUT/'claim.json').read_text());cls.old,cls.ob=rd(cls.c['source_model']);cls.path=Path(cls.c['source_model']) if RED else OUT/'candidate/bloco_baixo_video_envelhecido_janelas_corrigidas.glb';cls.doc,cls.blob=rd(cls.path);cls.oldtris=triangles(cls.old,cls.ob);cls.tris=triangles(cls.doc,cls.blob)
        if not RED:cls.m=json.loads((cls.path.parent/'manifest.json').read_text())

    def test_no_offwindow_exposed_vertical_bevels_any_target_anycolor(self):
        tr=self.tris['POSITION'];norm=self.tris['NORMAL'];offenders=[]
        for o in self.c['openings']:
            s=o['side'];start,end=np.asarray(o['storey'],np.float32);lo,hi=np.asarray(o['opening'],np.float32)
            for edge in o['edges']:
                region=(abs(tr[:,:,0]-edge).max(axis=1)<.00321)&(np.ptp(tr[:,:,0],axis=1)<.00321)&((tr[:,:,2]*s>4.4967).all(axis=1))&((tr[:,:,2]*s<4.5002).all(axis=1))&((norm[:,:,2]*s>.5).all(axis=1))&(tr[:,:,1].min(axis=1)>=start-2e-6)&(tr[:,:,1].max(axis=1)<=end+2e-6);outside=(tr[:,:,1].min(axis=1)<lo-2e-6)|(tr[:,:,1].max(axis=1)>hi+2e-6);sloped=(tr[:,:,2]*s<4.49999).any(axis=1);found=np.flatnonzero(region&outside&sloped)
                if len(found):offenders.append((o['id'],float(edge),len(found)))
        self.assertEqual(offenders,[],'Unwanted geometric lines remain at other windows regardless of color')

    def test_claim_inventory_all_real_components_covered(self):
        self.assertEqual(len(self.c['openings']),171);self.assertEqual(sum(o['side']==1 for o in self.c['openings']),81);self.assertEqual(sum(o['side']==-1 for o in self.c['openings']),90);self.assertEqual(len(self.c['excluded']),7)
        parts=self.old['nodes'][0]['extras']['components']
        for o in self.c['openings']:
            a,b,sill,head=[parts[i] for i in o['component_indices']];self.assertEqual(sill['center'][0],o['center_x']);self.assertEqual(sill['center'][1]+sill['size'][1]/2,o['opening'][0]);self.assertEqual(head['center'][1]-head['size'][1]/2,o['opening'][1]);self.assertEqual(a['center'][1]-a['size'][1]/2,o['storey'][0]);self.assertEqual(a['center'][1]+a['size'][1]/2,o['storey'][1])
        self.assertEqual(set(self.m['per_aperture']),{o['id'] for o in self.c['openings']})
        for value in self.m['per_aperture'].values():self.assertEqual(value['sides'],[0,1]);self.assertGreater(value['fragments'],0)

    def test_all_unrelated_document_data_binary_images_materials_exact(self):
        d=copy.deepcopy(self.doc);d['meshes'][1]['primitives'][0]=copy.deepcopy(self.old['meshes'][1]['primitives'][0]);d['nodes'][0]['extras'].pop('window_lines_all120');d['accessors']=d['accessors'][:len(self.old['accessors'])];d['bufferViews']=d['bufferViews'][:len(self.old['bufferViews'])];d['buffers']=copy.deepcopy(self.old['buffers']);self.assertEqual(d,self.old);self.assertEqual(self.blob[:len(self.ob)],self.ob)
        self.assertEqual(self.doc['meshes'][45],self.old['meshes'][45]);self.assertEqual(self.doc['meshes'][1]['primitives'][1],self.old['meshes'][1]['primitives'][1])

    def test_unaffected_original_triangles_all_corner_attributes_preserved(self):
        a=self.oldtris;b=self.tris;changed={row['source_triangle'] for row in self.m['changed_details']};self.assertEqual(len(changed),self.m['changed_source_triangles']);keys=list(a);oldpack=np.concatenate([a[k] for k in keys],axis=2).astype('<f4');newpack=np.concatenate([b[k] for k in keys],axis=2).astype('<f4');required=Counter(t.tobytes() for i,t in enumerate(oldpack) if i not in changed);actual=Counter(t.tobytes() for t in newpack);self.assertFalse(required-actual,'Unrelated wall triangles changed or missing')
        byid={o['id']:o for o in self.c['openings']}
        for row in self.m['changed_details']:
            o=byid[row['aperture']];old=np.asarray(row['positions_before']);new=np.asarray(row['positions_after']);np.testing.assert_array_equal(new[:,:2],old[:,:2]);np.testing.assert_array_equal(new[:,2],o['side']*4.5);self.assertLessEqual(float(abs(new[:,2]-old[:,2]).max()),.00321);self.assertLess(float(abs(new[:,0]-o['edges'][row['side']]).max()),.00321);lo,hi=np.asarray(o['opening'],np.float32);self.assertTrue(new[:,1].max()<=lo+2e-6 or new[:,1].min()>=hi-2e-6)

    def test_real_resource_indices_tangents_and_no_degenerate_geometry(self):
        a=h.Audit(self.path);self.assertEqual(a.run()['errors'],[]);self.assertEqual(a.stats['degenerate_triangles'],0);self.assertTrue(h.audit_tangent_basis(a)['passed']);self.assertEqual(a.stats['triangles'],self.m['triangles']);self.assertEqual(sha(self.path),self.m['sha256'])

    def test_accepted_source_STOP_and_protected_models_exact(self):
        self.assertEqual(sha(self.c['source_model']),self.c['source_sha256']);self.assertEqual(sha(self.c['source_approval']),self.c['source_approval_sha256']);self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),self.c['STOP_sha256'])
        for key in ('protected_models','preserved_documents'):
            for path,digest in self.c[key].items():self.assertEqual(sha(path),digest)

    def test_fresh_output_guards(self):
        mod=runpy.run_path(str(T/'build_window_lines_all120.py'))
        for path in [OUT/'candidate',OUT.parent/'unowned-allwindow-output']:
            with patch.dict(os.environ,{'WINDOW_LINES_ALL120_OUT':str(path)}):
                with self.assertRaisesRegex(RuntimeError,'Fresh owned'):mod['main']()
        self.assertFalse((OUT.parent/'unowned-allwindow-output').exists())

    def test_six_actual_captures_and_unchanged_native_assemblies(self):
        from PIL import Image
        captures={}
        for case,views in [('before',['frente_comum','traseira']),('after',['frente_comum','frente_desnivelada','traseira','fachada'])]:
            for view in views:
                m=json.loads((OUT/case/('capture-'+view)/'manifest.json').read_text());captures[(case,view)]=m;self.assertEqual(sha(m['model']),m['model_sha256']);self.assertEqual(sha(m['render']),m['render_sha256']);self.assertEqual(sha(T/'render_window_lines_all120.py'),m['adapter_sha256']);self.assertEqual(m['imported_meshes'],138);self.assertEqual(m['imported_triangles'],118430 if case=='before' else self.m['triangles']);self.assertTrue(m['frame']['all_target_bounds_inside'])
                with Image.open(m['render']) as im:im.load();self.assertEqual(list(im.size),m['resolution'])
        for view in ['frente_comum','traseira']:
            before=captures[('before',view)];after=captures[('after',view)]
            for key in ['camera_position','camera_rotation','target','lens','resolution','scene','material_probe','model_bounds']:self.assertEqual(before[key],after[key])
            changed=[k for k in before['original_native_signatures'] if before['original_native_signatures'][k]!=after['original_native_signatures'][k]];self.assertEqual(changed,['exposed_aggregate_facade'])
        main=captures[('after','frente_comum')]
        for (case,view),m in captures.items():
            if case=='after':self.assertEqual(m['original_native_signatures'],main['original_native_signatures'])


if __name__=='__main__':
    suite=unittest.TestSuite([AllWindowLines('test_no_offwindow_exposed_vertical_bevels_any_target_anycolor')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(AllWindowLines)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
