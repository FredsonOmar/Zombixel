"""Check sign-only replacement against immutable v5 bytes and actual export."""
from pathlib import Path
import copy
import hashlib
import importlib.util
import json
import sys
import unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
from validate import Audit
spec=importlib.util.spec_from_file_location('v5_observer',ROOT/'ferramentas/soviet_grocery_store/v5/verify.py')
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
BASE=ROOT/'output/soviet-grocery-store/v6-reference-sign'
SOURCE=ROOT/'output/soviet-grocery-store/v5-no-blue/candidate/soviet_grocery_store_v5.glb'
MODEL=BASE/'candidate-b/soviet_grocery_store_v6.glb'
TARGET='Grocery - Weathered ivory raised letters'

class SignChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a=Audit(SOURCE);cls.b=Audit(MODEL);cls.ra=cls.a.run();cls.rb=cls.b.run()
        cls.before=old.primitive_signatures(cls.a);cls.after=old.primitive_signatures(cls.b)
    def test_structural_audit(self):self.assertFalse(self.rb['errors'])
    def test_only_sign_mesh_changes(self):
        self.assertEqual(set(self.before),set(self.after))
        self.assertNotEqual(self.before[TARGET],self.after[TARGET])
        self.assertEqual({k:v for k,v in self.before.items() if k!=TARGET},{k:v for k,v in self.after.items() if k!=TARGET})
    def test_all_materials_exact(self):self.assertEqual(self.a.doc['materials'],self.b.doc['materials'])
    def test_all_image_bytes_exact_and_decoded(self):self.assertEqual(old.images(self.a),old.images(self.b))
    def test_explicit_user_language_override_in_actual_model(self):
        node=next(n for n in self.b.doc['nodes'] if n['name']==TARGET)
        self.assertEqual(node['extras']['sign_text'],'ПРОДУКТЫ')
        self.assertEqual(node['extras']['sign_language'],'ru')
        self.assertNotIn('extras',next(n for n in self.a.doc['nodes'] if n['name']==TARGET))
    def test_sign_fits_existing_red_fascia(self):
        node=next(n for n in self.b.doc['nodes'] if n['name']==TARGET)
        p=self.b.doc['meshes'][node['mesh']]['primitives'][0]
        xyz=np.array(self.b.accessor(p['attributes']['POSITION'])[1])
        lo=xyz.min(0);hi=xyz.max(0)
        np.testing.assert_allclose(lo,[1.045,3.69,3.55],atol=0.00001,rtol=0)
        np.testing.assert_allclose(hi,[4.495,4.27,3.64],atol=0.00001,rtol=0)
        self.assertGreater(lo[1],3.58);self.assertLess(hi[1],4.35)
    def test_no_blue_scrawl_restored(self):self.assertFalse(any('scrawl' in n['name'].lower() for n in self.b.doc['nodes']))
    def test_other_scene_resources_preserved(self):
        for key in ('asset','textures','samplers','extensionsUsed','scene','scenes'):self.assertEqual(self.a.doc[key],self.b.doc[key])
    def test_RED_protected_wall_change_detected(self):
        mutated=copy.deepcopy(self.after)
        name='Grocery - Textured weathered mineral plaster'
        mutated[name][2][0][0]['pbrMetallicRoughness']['metallicFactor']=1
        self.assertNotEqual({k:v for k,v in self.before.items() if k!=TARGET},{k:v for k,v in mutated.items() if k!=TARGET})
    def test_original_v5_unchanged(self):self.assertEqual(hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'27a815fd0dc52d61be28c053dc49b4b0a4ed93da0bc7396ff984adeff11b1544')

if __name__=='__main__':
    path=BASE/'preservation.json'
    if path.exists():raise FileExistsError(path)
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(SignChecks))
    receipt={'tests':result.testsRun,'passed':result.wasSuccessful(),'failures':len(result.failures),'errors':len(result.errors),'sha256':hashlib.sha256(MODEL.read_bytes()).hexdigest(),'text':'ПРОДУКТЫ','all_unrelated_components_attributes_exact':{k:v for k,v in SignChecks.before.items() if k!=TARGET}=={k:v for k,v in SignChecks.after.items() if k!=TARGET},'all_images_preserved':old.images(SignChecks.a)==old.images(SignChecks.b),'statistics':SignChecks.rb['statistics']}
    path.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(receipt,ensure_ascii=False))
    if not result.wasSuccessful():raise SystemExit(1)
