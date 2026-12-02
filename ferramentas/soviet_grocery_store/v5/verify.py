"""Independent scoped-preservation observer for removing the blue wall scrawl."""
from pathlib import Path
import copy
import hashlib
import io
import json
import sys
import unittest
from PIL import Image
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
from validate import Audit
BASE=ROOT/'output/soviet-grocery-store/v5-no-blue'
SRC=ROOT/'output/soviet-grocery-store/v4-localized-finish/candidate-d/soviet_grocery_store_v4.glb'
DST=BASE/'candidate/soviet_grocery_store_v5.glb'
ROLE='Generic blue grey faded scrawl'


def primitive_signatures(a):
    signatures={}
    for node in a.doc['nodes']:
        if 'mesh' not in node:continue
        m=a.doc['meshes'][node['mesh']]
        parts=[]
        for p in m['primitives']:
            material=a.doc['materials'][p['material']]
            channels={}
            for name,index in {**p['attributes'],'INDICES':p['indices']}.items():
                ac=copy.deepcopy(a.doc['accessors'][index]);view=ac.pop('bufferView')
                channels[name]=(ac,hashlib.sha256(a.view(view)[0]).hexdigest())
            parts.append((material,channels))
        n=copy.deepcopy(node);n.pop('mesh')
        signatures[node['name']]=(n,m['name'],parts)
    return signatures


def images(a):
    result={}
    for i in a.doc['images']:
        payload=bytes(a.view(i['bufferView'])[0])
        with Image.open(io.BytesIO(payload)) as im:im.load()
        result[i['name']]=hashlib.sha256(payload).hexdigest()
    return result


class RemovalChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a=Audit(SRC);cls.b=Audit(DST)
        cls.ra=cls.a.run();cls.rb=cls.b.run()
        cls.old=primitive_signatures(cls.a);cls.new=primitive_signatures(cls.b)
        cls.target='Grocery - '+ROLE
        cls.expected={k:v for k,v in cls.old.items() if k!=cls.target}
    def test_current_GLb_audit_clean(self):self.assertFalse(self.rb['errors'])
    def test_RED_original_has_blue_scrawl_GREEN_candidate_has_none(self):
        self.assertIn(self.target,self.old);self.assertNotIn(self.target,self.new)
        self.assertFalse(any(m['name']==ROLE for m in self.b.doc['materials']))
    def test_only_one_whole_semantic_mesh_removed(self):
        self.assertEqual(set(self.old)-set(self.new),{self.target});self.assertEqual(set(self.new)-set(self.old),set())
    def test_every_other_exported_channel_byte_and_transform_preserved(self):self.assertEqual(self.expected,self.new)
    def test_all_materials_except_blue_unchanged(self):
        self.assertEqual([m for m in self.a.doc['materials'] if m['name']!=ROLE],self.b.doc['materials'])
    def test_all_ten_image_bytes_unchanged_and_decoded(self):
        self.assertEqual(images(self.a),images(self.b));self.assertEqual(len(images(self.b)),10)
    def test_removed_triangle_count(self):self.assertEqual(self.ra['statistics']['triangles']-self.rb['statistics']['triangles'],1680)
    def test_no_orphan_blue_accessor_views(self):
        self.assertEqual(len(self.a.doc['accessors'])-len(self.b.doc['accessors']),5)
        self.assertEqual(len(self.a.doc['bufferViews'])-len(self.b.doc['bufferViews']),5)
    def test_unrelated_runtime_resources_and_settings_equal(self):
        for key in ('asset','textures','samplers','extensionsUsed','scene'):self.assertEqual(self.a.doc[key],self.b.doc[key])
        self.assertEqual([self.a.doc['nodes'][i]['name'] for i in self.a.doc['scenes'][0]['nodes'] if i!=4],[self.b.doc['nodes'][i]['name'] for i in self.b.doc['scenes'][0]['nodes']])
    def test_RED_protected_wall_change_detected(self):
        mutated=copy.deepcopy(self.new)
        name='Grocery - Textured weathered mineral plaster'
        mutated[name][2][0][0]['pbrMetallicRoughness']['metallicFactor']=1
        self.assertNotEqual(self.expected,mutated)
    def test_preserved_prior_file_hash(self):
        self.assertEqual(hashlib.sha256(SRC.read_bytes()).hexdigest(),'f48b55b60dfa3d35284121b7afe946a0881e625dbec41cbb86ae37c7055fbc0d')

if __name__=='__main__':
    report=BASE/'preservation.json'
    if report.exists():raise FileExistsError(report)
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(RemovalChecks))
    receipt={'tests':result.testsRun,'passed':result.wasSuccessful(),'failures':len(result.failures),'errors':len(result.errors),'baseline_sha256':hashlib.sha256(SRC.read_bytes()).hexdigest(),'model_sha256':hashlib.sha256(DST.read_bytes()).hexdigest(),'removed_role':ROLE,'removed_triangles':1680,'remaining_statistics':RemovalChecks.rb['statistics'],'unrelated_semantic_meshes_exact':RemovalChecks.expected==RemovalChecks.new,'all_image_bytes_exact':images(RemovalChecks.a)==images(RemovalChecks.b)}
    report.write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(receipt))
    if not result.wasSuccessful():raise SystemExit(1)
