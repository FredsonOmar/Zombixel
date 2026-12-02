"""Independent exact-scope tests for optical entrance glass and no fake backing."""
from pathlib import Path
import copy,hashlib,io,json,os,struct,sys,unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-grocery-store/v9-glass'
SOURCE=ROOT/'output/soviet-grocery-store/v8-entrance/candidate-c/soviet_grocery_store_v8.glb'
MODEL=Path(os.environ.get('GROCERY_V9_MODEL',str(BASE/'candidate/soviet_grocery_store_v9.glb')))
sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
from validate import Audit
OLD_NAME='V8 Entrance authored opaque olive brown glazing approximation'
NEW_NAME='V9 Entrance clear optical glass'
BACK='V8 Entrance dark cosmetic backing'

def binary_chunk(path):
 b=path.read_bytes();n=struct.unpack_from('<I',b,12)[0];return b[20+n:]

class GlassChecks(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.a=Audit(SOURCE);cls.b=Audit(MODEL);cls.ra=cls.a.run();cls.rb=cls.b.run()
  cls.mi=next(i for i,m in enumerate(cls.a.doc['materials']) if m['name']==OLD_NAME)
  cls.ni=next(i for i,n in enumerate(cls.a.doc['nodes']) if n['name']==BACK);cls.mesh=cls.a.doc['nodes'][cls.ni]['mesh']
 def test_audit_no_errors(self):self.assertEqual(self.rb['errors'],[]);self.assertEqual(self.rb['statistics']['degenerate_triangles'],0)
 def test_BIN_chunk_including_padding_exact(self):self.assertEqual(binary_chunk(SOURCE),binary_chunk(MODEL))
 def test_geometry_resource_arrays_and_images_exact(self):
  for k in ('accessors','bufferViews','buffers','images','textures','samplers'):self.assertEqual(self.a.doc[k],self.b.doc[k])
  for a,b in zip(self.a.doc['images'],self.b.doc['images']):
   x=bytes(self.a.view(a['bufferView'])[0]);y=bytes(self.b.view(b['bufferView'])[0]);self.assertEqual(x,y)
   with Image.open(io.BytesIO(y)) as im:im.load()
 def test_single_backing_cube_removed_with_coherent_remapping(self):
  meshes=copy.deepcopy(self.a.doc['meshes']);removed=meshes.pop(self.mesh);self.assertEqual(meshes,self.b.doc['meshes'])
  self.assertEqual(sum(self.a.doc['accessors'][p['indices']]['count']//3 for p in removed['primitives']),12)
  nodes=copy.deepcopy(self.a.doc['nodes']);nodes.pop(self.ni)
  for n in nodes:
   if n['mesh']>self.mesh:n['mesh']-=1
  self.assertEqual(nodes,self.b.doc['nodes']);self.assertFalse(any(n['name']==BACK for n in nodes))
  scenes=copy.deepcopy(self.a.doc['scenes'])
  for s in scenes:s['nodes']=[i-1 if i>self.ni else i for i in s['nodes'] if i!=self.ni]
  self.assertEqual(scenes,self.b.doc['scenes'])
 def test_exact_allowed_material_change_only(self):
  expected=copy.deepcopy(self.a.doc['materials'])
  expected[self.mi]={'doubleSided':True,'name':NEW_NAME,'pbrMetallicRoughness':{'baseColorFactor':[.94,.98,1,1],'metallicFactor':0,'roughnessFactor':.08},'alphaMode':'OPAQUE','extensions':{'KHR_materials_transmission':{'transmissionFactor':1},'KHR_materials_ior':{'ior':1.5}}}
  self.assertEqual(expected,self.b.doc['materials'])
 def test_baseline_RED_opaque_candidate_GREEN_transmission_no_painted_map(self):
  old=self.a.doc['materials'][self.mi];new=self.b.doc['materials'][self.mi]
  self.assertNotIn('KHR_materials_transmission',old.get('extensions',{}));self.assertIn('baseColorTexture',old['pbrMetallicRoughness'])
  self.assertEqual(new['extensions']['KHR_materials_transmission']['transmissionFactor'],1);self.assertNotIn('baseColorTexture',new['pbrMetallicRoughness'])
  self.assertEqual(new['alphaMode'],'OPAQUE');self.assertEqual(new['pbrMetallicRoughness']['baseColorFactor'][3],1)
 def test_six_existing_pane_users_and_no_other_users(self):
  users=[n['name'] for n in self.b.doc['nodes'] if any(p['material']==self.mi for p in self.b.doc['meshes'][n['mesh']]['primitives'])]
  self.assertEqual(set(users),{'V8 Entrance '+group+' glazing '+str(i) for group in ('lower','transom') for i in range(3)})
  self.assertEqual(len(users),6)
 def test_all_other_JSON_fields_exact(self):
  a=copy.deepcopy(self.a.doc);b=copy.deepcopy(self.b.doc)
  for k in ('nodes','meshes','scenes','materials','extensionsUsed','extensionsRequired'):a.pop(k,None);b.pop(k,None)
  self.assertEqual(a,b)
  self.assertEqual(set(self.b.doc['extensionsUsed']),set(self.a.doc.get('extensionsUsed',[]))|{'KHR_materials_transmission','KHR_materials_ior'})
  self.assertEqual(set(self.b.doc['extensionsRequired']),set(self.a.doc.get('extensionsRequired',[]))|{'KHR_materials_transmission'})
 def test_no_blocker_in_finite_segments_immediately_behind_pane_samples(self):
  tris=[]
  for node in self.b.doc['nodes']:
   for p in self.b.doc['meshes'][node['mesh']]['primitives']:
    if p['material']==self.mi:continue
    pos=np.array(self.b.accessor(p['attributes']['POSITION'])[1]);ids=np.array(self.b.accessor(p['indices'])[1],dtype=int).reshape(-1,3)
    tris.extend(pos[ids])
  tris=np.array(tris)
  # Samples avoid applied notices, pull and frame. glTF Y=height, Z faces outside.
  samples=[(-3.79,1.82),(-3.79,2.97),(-3.60,3.30),(-2.32,1.90),(-2.32,2.80),(-2.70,3.30),(-2.00,1.85),(-1.67,2.96),(-1.84,3.30)]
  for x,h in samples:
   o=np.array([x,h,3.312]);direction=np.array([0,0,-1.]);v0=tris[:,0];e1=tris[:,1]-v0;e2=tris[:,2]-v0;pv=np.cross(np.broadcast_to(direction,e2.shape),e2);det=np.einsum('ij,ij->i',e1,pv);valid=np.abs(det)>1e-9;inv=np.zeros(len(det));inv[valid]=1/det[valid];tv=o-v0;u=np.einsum('ij,ij->i',tv,pv)*inv;qv=np.cross(tv,e1);v=qv@direction*inv;t=np.einsum('ij,ij->i',e2,qv)*inv
   hits=valid&(u>=0)&(v>=0)&(u+v<=1)&(t>0)&(t<.09);self.assertFalse(hits.any(),f'Artificial opaque blocker behind sample {x,h}')
 def test_previous_approved_bytes_preserved(self):
  self.assertEqual(hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'e1191622f9ef3a339999cce22bb60d1e4542fd12b24678da18613f6e5557de02')
  sign=ROOT/'output/soviet-grocery-store/v6-reference-sign/candidate-b/soviet_grocery_store_v6.glb';self.assertEqual(hashlib.sha256(sign.read_bytes()).hexdigest(),'3b8a168ae5217433b012f579e131f322450a9be37ace6c3cd41208462f78c9e7')

if __name__=='__main__':
 dest=BASE/'preservation.json'
 if dest.exists():raise FileExistsError(dest)
 r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(GlassChecks))
 out={'tests':r.testsRun,'passed':r.wasSuccessful(),'sha256':hashlib.sha256(MODEL.read_bytes()).hexdigest(),'statistics':GlassChecks.rb['statistics'],'limits':'Finite aperture samples, structural material checks and exact scope preservation; actual optical import/render checked separately, no native game integration.'}
 dest.write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8');print(json.dumps(out))
 if not r.wasSuccessful():raise SystemExit(1)
