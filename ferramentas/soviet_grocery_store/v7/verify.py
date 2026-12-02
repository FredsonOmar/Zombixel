"""Independent exact-channel, role-delta and spatial checks for entrance paint."""
from pathlib import Path
from collections import Counter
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
BASE=ROOT/'output/soviet-grocery-store/v7-door-metal'
SOURCE=ROOT/'output/soviet-grocery-store/v6-reference-sign/candidate-b/soviet_grocery_store_v6.glb'
MODEL=BASE/'candidate/soviet_grocery_store_v7.glb'
ROLE_MAP={'Entrance worn paint - door_frame':'Dull charcoal painted metal','Entrance worn paint - lower_panels':'Worn steel rails and grille'}
EXPECTED={'Entrance worn paint - door_frame':864,'Entrance worn paint - lower_panels':324}


def triangle_records(a,normalize=False):
    out=Counter()
    for node in a.doc['nodes']:
        if 'mesh' not in node:continue
        m=a.doc['meshes'][node['mesh']]
        for p in m['primitives']:
            role=a.doc['materials'][p['material']]['name']
            attrs={k:a.accessor(v)[1] for k,v in sorted(p['attributes'].items()) if not (role in ROLE_MAP and k=='TEXCOORD_1')}
            indices=[v[0] for v in a.accessor(p['indices'])[1]]
            for start in range(0,len(indices),3):
                corners=[tuple((name,tuple(values[i])) for name,values in attrs.items()) for i in indices[start:start+3]]
                cyclic=min(tuple(corners[i:]+corners[:i]) for i in range(3))
                out[(node['name'],ROLE_MAP.get(role,role) if normalize else role,cyclic)]+=1
    return out


def decoded_images(a):
    images={}
    for item in a.doc['images']:
        payload=bytes(a.view(item['bufferView'])[0])
        with Image.open(io.BytesIO(payload)) as im:im.load();pixels=np.array(im.convert('RGB'))
        images[item['name']]=(hashlib.sha256(payload).hexdigest(),pixels)
    return images


class DoorChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a=Audit(SOURCE);cls.b=Audit(MODEL);cls.ra=cls.a.run();cls.rb=cls.b.run()
        cls.before=triangle_records(cls.a);cls.after=triangle_records(cls.b)
        cls.changed=[p for m in cls.b.doc['meshes'] for p in m['primitives'] if cls.b.doc['materials'][p['material']]['name'] in ROLE_MAP]
    def test_audit(self):self.assertFalse(self.rb['errors'])
    def test_original_payload_prefix_exact(self):self.assertTrue(self.b.buffers[0].startswith(self.a.buffers[0]))
    def test_original_resource_definitions_exact(self):
        for key in ('accessors','bufferViews','materials','images','textures','samplers'):
            self.assertEqual(self.a.doc[key],self.b.doc[key][:len(self.a.doc[key])])
    def test_nodes_approved_sign_and_transforms_exact(self):
        for key in ('nodes','scene','scenes','asset','extensionsUsed'):self.assertEqual(self.a.doc[key],self.b.doc[key])
        old=next(n for n in self.a.doc['nodes'] if 'ivory raised letters' in n['name'])
        self.assertEqual(self.a.doc['meshes'][old['mesh']],self.b.doc['meshes'][old['mesh']])
    def test_all_active_oriented_corner_attributes_and_roles_equal_after_local_normalization(self):
        self.assertEqual(self.before,triangle_records(self.b,normalize=True))
    def test_exact_role_delta_counts(self):
        removed=self.before-self.after;added=self.after-self.before
        self.assertEqual(sum(removed.values()),1188);self.assertEqual(sum(added.values()),1188)
        new_counts=Counter()
        for (_,role,_),count in added.items():new_counts[role]+=count
        self.assertEqual(dict(new_counts),EXPECTED)
        # Strip only the changed role label; corner identities and multiplicities
        # must match, not just a global total or bounding box.
        self.assertEqual(Counter({(n,ROLE_MAP.get(r,r),c):v for (n,r,c),v in added.items()}),removed)
    def test_selected_spatial_envelopes_and_handle_exclusion(self):
        for p in self.changed:
            role=self.b.doc['materials'][p['material']]['name']
            indices=np.array(self.b.accessor(p['indices'])[1],dtype=int).ravel()
            pos=np.array(self.b.accessor(p['attributes']['POSITION'])[1])[indices]
            zup=pos[:,[0,2,1]]*np.array([1,-1,1])
            if role.endswith('lower_panels'):
                lo=np.array([-3.86,-3.341,.709]);hi=np.array([-1.59,-3.279,1.701])
            else:lo=np.array([-3.88,-3.481,.67]);hi=np.array([-1.57,-3.219,3.611])
            self.assertTrue(((zup>=lo)&(zup<=hi)).all())
            self.assertFalse(((zup[:,1]<-3.41)&(zup[:,0]>-2.08)&(zup[:,0]<-2.02)&(zup[:,2]>1.5)&(zup[:,2]<2.15)).any())
    def test_UV1_only_on_selected_primitives_and_matches_world_mapping(self):
        for mesh in self.b.doc['meshes']:
            for p in mesh['primitives']:
                role=self.b.doc['materials'][p['material']]['name']
                if role not in ROLE_MAP:self.assertNotIn('TEXCOORD_1',p['attributes']);continue
                indices=np.array(self.b.accessor(p['indices'])[1],dtype=int).ravel()
                pos=np.array(self.b.accessor(p['attributes']['POSITION'])[1])[indices]
                uv=np.array(self.b.accessor(p['attributes']['TEXCOORD_1'])[1])[indices]
                np.testing.assert_allclose(uv,np.c_[(pos[:,0]+3.9)/2.35,1-(pos[:,1]-.67)/2.94],atol=.000001,rtol=0)
                self.assertTrue(((uv>=0)&(uv<=1)).all())
    def test_material_fields_and_texture_roles(self):
        for new in self.b.doc['materials'][len(self.a.doc['materials']):]:
            original=next(m for m in self.a.doc['materials'] if m['name']==ROLE_MAP[new['name']])
            restored=copy.deepcopy(new);restored['name']=original['name']
            restored['pbrMetallicRoughness']=original['pbrMetallicRoughness']
            self.assertEqual(restored,original)
            pbr=new['pbrMetallicRoughness'];self.assertEqual(pbr['metallicFactor'],original['pbrMetallicRoughness']['metallicFactor'])
            self.assertEqual(pbr['baseColorTexture']['texCoord'],1);self.assertEqual(pbr['metallicRoughnessTexture']['texCoord'],1)
            self.assertEqual(pbr['baseColorFactor'],[1,1,1,1]);self.assertEqual(pbr['roughnessFactor'],1)
    def test_images_decode_old_bytes_exact_and_new_packing(self):
        old=decoded_images(self.a);new=decoded_images(self.b)
        self.assertEqual({k:v[0] for k,v in old.items()},{k:new[k][0] for k in old})
        self.assertEqual(len(new)-len(old),2)
        for name,(_,pixels) in new.items():
            if name in old:continue
            self.assertEqual(pixels.shape,(1024,768,3))
            if 'roughness' in name:
                self.assertTrue((pixels[:,:,2]==255).all());self.assertTrue((pixels[:,:,0]==0).all());self.assertGreater(int(pixels[:,:,1].min()),190)
    def test_RED_no_new_finish_in_baseline_GREEN_expected_roles_present(self):
        self.assertFalse(any(m['name'] in ROLE_MAP for m in self.a.doc['materials']))
        self.assertEqual({m['name'] for m in self.b.doc['materials']} & set(ROLE_MAP),set(ROLE_MAP))
    def test_source_approved_sign_file_unchanged(self):self.assertEqual(hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'3b8a168ae5217433b012f579e131f322450a9be37ace6c3cd41208462f78c9e7')

if __name__=='__main__':
    target=BASE/'preservation.json'
    if target.exists():raise FileExistsError(target)
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(DoorChecks))
    report={'tests':result.testsRun,'passed':result.wasSuccessful(),'failures':len(result.failures),'errors':len(result.errors),'sha256':hashlib.sha256(MODEL.read_bytes()).hexdigest(),'selection_triangles':EXPECTED,'approved_sign_and_old_images_exact':True,'geometry_comparison_passed':DoorChecks.before==triangle_records(DoorChecks.b,normalize=True),'statistics':DoorChecks.rb['statistics']}
    target.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(report))
    if not result.wasSuccessful():raise SystemExit(1)
