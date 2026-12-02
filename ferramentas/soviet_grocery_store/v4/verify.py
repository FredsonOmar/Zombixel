"""Independent image-only GLB observer, RED controls and surface-distribution checks."""
from pathlib import Path
import copy
import hashlib
import io
import json
import sys
import unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
from validate import Audit
BASE=ROOT/'output/soviet-grocery-store/v4-localized-finish'
SOURCE=ROOT/'output/soviet-grocery-store/v3-reference-study/model-r3/soviet_grocery_store_v3.glb'
CANDIDATE=BASE/'candidate-d/soviet_grocery_store_v4.glb'
ALLOWED={r+'-'+s for r in ('cream','red','concrete') for s in ('base','normal','roughness')}

def normalized(doc):
    d=copy.deepcopy(doc)
    d['buffers'][0]['byteLength']=0
    image_views={im['bufferView'] for im in d['images'] if im['name'] in ALLOWED}
    for i,view in enumerate(d['bufferViews']):
        view['byteOffset']=0
        if i in image_views:view['byteLength']=0
    return d


def compare(a,b):
    image_views={x['bufferView']:x['name'] for x in a.doc['images']}
    same=[];changed=[]
    for i in range(len(a.doc['bufferViews'])):
        x=bytes(a.view(i)[0]);y=bytes(b.view(i)[0])
        (same if x==y else changed).append(i)
    return {
        'JSON_except_allowed_storage_offsets_lengths_equal':normalized(a.doc)==normalized(b.doc),
        'exact_nonimage_views_equal':all(i in image_views for i in changed),
        'changed_image_names':sorted(image_views.get(i,'NON_IMAGE_VIEW_'+str(i)) for i in changed),
        'exact_preserved_view_count':len(same),
        'changed_view_count':len(changed),
        'accessors_exact':all(a.accessor(i)[1]==b.accessor(i)[1] for i in range(len(a.doc['accessors']))),
        'glazing_image_exact':all(bytes(a.view(i)[0])==bytes(b.view(i)[0]) for i,name in image_views.items() if name=='glazing-base'),
    }


def image(a,name):
    record=next(x for x in a.doc['images'] if x['name']==name)
    data=bytes(a.view(record['bufferView'])[0])
    with Image.open(io.BytesIO(data)) as im:im.load();return np.asarray(im.convert('RGB'))


def distribution(pixels):
    h=pixels.shape[0]
    # Neutral mineral undercoat in a terracotta base-colour image. Independent of
    # the producer's authoring masks; all inputs are the actual embedded pixels.
    p=pixels.astype(np.int16)
    lost=(p[:,:,0]-p[:,:,1]<30)&(p[:,:,0]>115)
    def area(z0,z1):return float(lost[int(h*(1-z1/6)):int(h*(1-z0/6))].mean())
    return {'upper_band':area(3.58,4.35),'lower_band':area(.34,1.27)}


class FinishChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a=Audit(SOURCE);cls.b=Audit(CANDIDATE)
        cls.old=cls.a.run();cls.new=cls.b.run();cls.diff=compare(cls.a,cls.b)
    def test_structural_audit(self):self.assertFalse(self.new['errors'])
    def test_all_nonstorage_JSON_preserved(self):self.assertTrue(self.diff['JSON_except_allowed_storage_offsets_lengths_equal'])
    def test_geometry_views_exact(self):self.assertTrue(self.diff['exact_nonimage_views_equal'])
    def test_accessor_values_exact(self):self.assertTrue(self.diff['accessors_exact'])
    def test_only_nine_expected_images_changed(self):self.assertEqual(self.diff['changed_image_names'],sorted(ALLOWED))
    def test_glazing_unchanged(self):self.assertTrue(self.diff['glazing_image_exact'])
    def test_all_materials_unchanged(self):self.assertEqual(self.a.doc['materials'],self.b.doc['materials'])
    def test_nodes_transforms_and_meshes_unchanged(self):
        for key in ('nodes','meshes','scenes','scene','accessors'):self.assertEqual(self.a.doc[key],self.b.doc[key])
    def test_all_images_decode_and_correct_channel_packing(self):
        for r in self.b.doc['images']:
            pixels=image(self.b,r['name'])
            self.assertGreater(pixels.size,0)
            if r['name'] in ALLOWED:self.assertEqual(pixels.shape,(1536,3072,3))
            if r['name'].endswith('-roughness'):
                self.assertTrue(np.all(pixels[:,:,0]==0) and np.all(pixels[:,:,2]==0))
                self.assertGreater(int(pixels[:,:,1].min()),190)
            if r['name'].endswith('-normal'):
                n=pixels.astype(np.float32)/255*2-1
                self.assertLess(float(np.max(abs(np.linalg.norm(n,axis=2)-1))),.015)
    def test_RED_baseline_not_localized_vs_GREEN_candidate(self):
        old=distribution(image(self.a,'red-base'));new=distribution(image(self.b,'red-base'))
        self.assertLess(old['lower_band']/max(old['upper_band'],.001),1.8)
        self.assertGreater(new['lower_band']/max(new['upper_band'],.001),1.8)
        self.assertTrue(.015<new['upper_band']<.12)
        self.assertTrue(.08<new['lower_band']<.26)
    def test_RED_corrupted_triangle_detected(self):
        # Changes in raw non-image resources must be detected, not merely count/bounds.
        mutated=copy.deepcopy(self.b)
        accessor=self.b.doc['meshes'][0]['primitives'][0]['attributes']['POSITION']
        view=self.b.doc['accessors'][accessor]['bufferView']
        data,offset,stride=mutated.views[view]
        bad=bytearray(data);bad[0]^=1;mutated.views[view]=(bad,offset,stride)
        self.assertFalse(compare(self.a,mutated)['exact_nonimage_views_equal'])
    def test_RED_changed_material_detected(self):
        changed=copy.deepcopy(self.b.doc)
        changed['materials'][0]['pbrMetallicRoughness']['roughnessFactor']=.05
        self.assertNotEqual(normalized(self.a.doc),normalized(changed))
    def test_source_hash_unchanged(self):
        self.assertEqual(hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'8290b52a9887afd829a2d6bce9b0d9447b5a5e3d685e0c38c94e62a55f4763e3')


if __name__=='__main__':
    report=BASE/'focused-validation-final.json'
    if report.exists():raise FileExistsError(report)
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(FinishChecks)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    receipt={'sha256':hashlib.sha256(CANDIDATE.read_bytes()).hexdigest(),'tests':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'passed':result.wasSuccessful(),'preservation':FinishChecks.diff,'distribution_before':distribution(image(FinishChecks.a,'red-base')),'distribution_after':distribution(image(FinishChecks.b,'red-base'))}
    report.write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(receipt))
    if not result.wasSuccessful():raise SystemExit(1)
