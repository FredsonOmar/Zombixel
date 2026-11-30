"""Independent98 exacttwo-pane selection and material/geometrypreservation."""
from pathlib import Path
import copy,hashlib,json,runpy,sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/window-first98';RED='--baseline' in sys.argv
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:prior=runpy.run_path(str(Path(__file__).with_name('test_panel96.py')),run_name='window98helpers')
finally:sys.argv=saved
h=prior['h'];arr=prior['arr'];ids=prior['ids'];tri=prior['tri'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def selected(t):return ((t[:,:,0]>6.97)&(t[:,:,0]<8.03)&(t[:,:,1]>4.08)&(t[:,:,1]<5.37)&(t[:,:,2]>4.14)&(t[:,:,2]<4.16)).all(axis=1)


class Window98(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=json.loads((OUT/'claim.json').read_text());cls.items=[]
        for row in cls.c['source_models']:
            old=h.Audit(Path(row['path']));new=h.Audit(Path(row['path']) if RED else OUT/'candidate'/row['case']/Path(row['path']).name)
            for obj in (old,new):
                report=obj.run()
                if report['errors']:raise AssertionError(report['errors'])
            cls.items.append((old,new))

    def test_two_darkneutral_local_glazing_materials_no_reconstructedreflection(self):
        spec={'first_window98_left_glazing':([.003,.0045,.004,.94],.14,'primary_window_glazing_1',6.98,7.35,.22),'first_window98_right_glazing':([.0055,.008,.0065,.92],.18,'primary_window_glazing_0',7.37,8.02,.35)}
        for old,new in self.items:
            self.assertIn('KHR_materials_specular',new.doc['extensionsUsed'])
            for name,(color,rough,source,x,X,specular) in spec.items():
                material=next((m for m in new.doc['materials'] if m['name']==name),None);self.assertIsNotNone(material);pbr=material['pbrMetallicRoughness'];self.assertEqual(pbr['baseColorFactor'],color);self.assertEqual(pbr['roughnessFactor'],rough);self.assertEqual(material['alphaMode'],'BLEND');self.assertNotIn('baseColorTexture',pbr)
                self.assertEqual(material['extensions']['KHR_materials_specular'],{'specularFactor':specular})
                orig=next(m for m in old.doc['materials'] if m['name']==source);expected=copy.deepcopy(material);expected.pop('extensions')
                for key in ('name','extras'):expected[key]=orig[key]
                expected['pbrMetallicRoughness']['baseColorFactor']=orig['pbrMetallicRoughness']['baseColorFactor'];expected['pbrMetallicRoughness']['roughnessFactor']=orig['pbrMetallicRoughness']['roughnessFactor'];self.assertEqual(expected,orig)
                index=new.doc['materials'].index(material);users=[tri(new,p) for m in new.doc['meshes'] for p in m['primitives'] if p['material']==index];self.assertEqual(len(users),1);t=users[0];self.assertEqual(len(t),28);np.testing.assert_array_equal(t.min(axis=(0,1)),np.float32((x,4.09,4.141)));np.testing.assert_array_equal(t.max(axis=(0,1)),np.float32((X,5.36,4.159)))

    def test_all_geometry_exact_nonscope_assignments_40images_and_oldmaterials(self):
        for old,new in self.items:
            self.assertEqual(len(new.doc['materials']),len(old.doc['materials'])+2);self.assertEqual(new.doc['materials'][:-2],old.doc['materials']);self.assertEqual(len(new.doc['images']),40);self.assertEqual(new.doc['images'],old.doc['images']);self.assertEqual(len(new.doc['meshes']),len(old.doc['meshes']));total=0
            for mi,m in enumerate(old.doc['meshes']):
                nm=new.doc['meshes'][mi];self.assertEqual(nm['name'],m['name']);expected_extra=[]
                for pi,p in enumerate(m['primitives']):
                    role=old.doc['materials'][p['material']]['name'];mask=selected(tri(old,p)) if role in ('primary_window_glazing_0','primary_window_glazing_1') else np.zeros(len(ids(old,p)),dtype=bool);q=nm['primitives'][pi]
                    if not mask.any():self.assertEqual(q,p);continue
                    self.assertEqual(int(mask.sum()),28);total+=int(mask.sum());newmat=len(old.doc['materials'])+(0 if role=='primary_window_glazing_1' else 1)
                    if mask.all():
                        expected=copy.deepcopy(p);expected['material']=newmat;self.assertEqual(q,expected)
                    else:
                        self.assertEqual({k:v for k,v in q.items() if k!='indices'},{k:v for k,v in p.items() if k!='indices'});np.testing.assert_array_equal(ids(new,q),ids(old,p)[~mask]);expected_extra.append((p,mask,newmat))
                self.assertEqual(len(nm['primitives']),len(m['primitives'])+len(expected_extra))
                for q,(p,mask,mat) in zip(nm['primitives'][len(m['primitives']):],expected_extra):
                    expected=copy.deepcopy(p);expected['material']=mat;expected['indices']=q['indices'];self.assertEqual(q,expected);np.testing.assert_array_equal(ids(new,q),ids(old,p)[mask])
            self.assertEqual(total,56)
            for image in old.doc['images']:self.assertEqual(bytes(new.view(image['bufferView'])[0]),bytes(old.view(image['bufferView'])[0]))
            def binary(obj):
                b=obj.path.read_bytes();n=int.from_bytes(b[12:16],'little');return b[28+n:]
            self.assertEqual(binary(new)[:len(binary(old))],binary(old));self.assertEqual(new.doc['accessors'][:len(old.doc['accessors'])],old.doc['accessors']);self.assertEqual(new.doc['bufferViews'][:len(old.doc['bufferViews'])],old.doc['bufferViews'])
            norm=copy.deepcopy(new.doc);norm['nodes'][0]['extras'].pop('first_window98');self.assertEqual(norm['extensionsUsed'],old.doc.get('extensionsUsed',[])+['KHR_materials_specular']);norm['extensionsUsed']=copy.deepcopy(old.doc['extensionsUsed'])
            for key in ('materials','meshes','accessors','bufferViews','buffers'):norm[key]=copy.deepcopy(old.doc[key])
            self.assertEqual(norm,old.doc);self.assertTrue(h.audit_tangent_basis(new)['passed']);self.assertEqual(new.stats['degenerate_triangles'],0)

    def test_scope_closures_reference_sourcecanonical_andSTOP(self):
        for row in self.c['source_models']:self.assertEqual(sha(row['path']),row['sha256'])
        for key in ('reference','secondary_reference','previous_delivery','top_approval','door_closure','cabinet_closure','canonical_receipt'):self.assertEqual(sha(self.c[key]),self.c[key+'_sha256'])
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),self.c['STOP_sha256'])
        for p,digest in json.loads(Path(self.c['previous_delivery']).read_text())['sources'].items():self.assertEqual(sha(p),digest)
        canonical=json.loads(Path(self.c['canonical_receipt']).read_text());self.assertEqual(len(canonical['protected_models']),14)
        for p,digest in canonical['protected_models'].items():self.assertEqual(sha(p),digest)
        for row in canonical['records']:self.assertEqual(sha(row['model']),row['model_sha256'])


if __name__=='__main__':
    suite=unittest.TestSuite([Window98('test_two_darkneutral_local_glazing_materials_no_reconstructedreflection')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(Window98)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
