"""Independent revision-04 preservation, map and frame validation."""
from pathlib import Path
import copy,hashlib,importlib.util,io,json,struct,sys,unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/commercial-office-tower/revision-04'
BASE=ROOT/'assets/environment_3d/commercial_office_tower/edificio_comercial_10_andares.glb'
MODEL=OUT/'candidate-b/edificio_comercial_realismo.glb'
spec=importlib.util.spec_from_file_location('v4_resource_observer',ROOT/'ferramentas/fuel_station/validate.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
ROLES={'FacadePier','FacadeRidge','FacadeTrim','FacadeGlass','CornerGlass','FacadeMullion','CornerMullion'}
COATS={'FacadePier','FacadeRidge','FacadeTrim'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def binary(path):
    raw=path.read_bytes();size=struct.unpack_from('<I',raw,12)[0];n=struct.unpack_from('<I',raw,20+size)[0];return raw[28+size:28+size+n]
def image(a,index):
    obj=a.doc['images'][index];raw=a.views[obj['bufferView']][0];im=Image.open(io.BytesIO(raw));im.load();return im
class MaterialChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a=module.Audit(MODEL);cls.result=cls.a.run();cls.old=module.Audit(BASE);cls.old.run()
        cls.meta=json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf8'));cls.new=cls.a.doc;cls.before=cls.old.doc
    def test_resources(self):self.assertEqual(self.result['errors'],[]);self.assertEqual(self.result['warnings'],[])
    def test_geometry_nodes_and_attributes_preserved(self):
        self.assertEqual(self.new['nodes'],self.before['nodes']);self.assertEqual(self.new['scenes'],self.before['scenes'])
        self.assertEqual(len(self.new['meshes']),len(self.before['meshes']))
        for old,new in zip(self.before['meshes'],self.new['meshes']):
            self.assertEqual(len(old['primitives']),len(new['primitives']))
            for p,q in zip(old['primitives'],new['primitives']):
                self.assertEqual(p['indices'],q['indices'])
                for name,idx in p['attributes'].items():
                    self.assertEqual(idx,q['attributes'][name]);before=self.old.accessor(idx)[1];after=self.a.accessor(idx)[1]
                    if name=='TANGENT' and self.before['materials'][p['material']]['name'] in COATS:
                        self.assertEqual([x[:3] for x in before],[x[:3] for x in after]);self.assertEqual([x[3] for x in before],[-x[3] for x in after])
                    else:self.assertEqual(before,after)
    def test_original_binary_only_declared_w_changed(self):
        a=bytearray(binary(BASE));b=binary(MODEL)
        for off in self.meta['tangent_w_repair']['w_float_offsets']:
            w=struct.unpack_from('<f',a,off)[0];struct.pack_into('<f',a,off,-w)
        self.assertEqual(bytes(a),b[:len(a)])
    def test_unselected_materials_exact(self):
        for i,m in enumerate(self.before['materials']):
            if m['name'] not in ROLES:self.assertEqual(m,self.new['materials'][i])
        for om,nm in zip(self.before['meshes'],self.new['meshes']):
            for p,q in zip(om['primitives'],nm['primitives']):
                original=self.before['materials'][p['material']]['name'];after=self.new['materials'][q['material']]
                if original in COATS:self.assertEqual(after['extras']['origin_material'],original)
                else:self.assertEqual(p['material'],q['material'])
    def test_material_map_slots_and_pixels(self):
        records=json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'));source=next(x for x in records['assets'] if x['asset_id']=='white_plaster_02')
        normal=np.asarray(Image.open(ROOT/source['maps']['normal_opengl']['path']).convert('RGB'))
        rough=np.asarray(Image.open(ROOT/source['maps']['roughness']['path']).convert('L'),dtype=float)/255
        expected=np.uint8(np.rint(np.clip(.92+(rough-rough.mean())*.55,.76,1)*255))
        used=set()
        for mesh in self.new['meshes']:
            for p in mesh['primitives']:
                m=self.new['materials'][p['material']]
                if m.get('extras',{}).get('origin_material') not in COATS:continue
                mr=m['pbrMetallicRoughness'];self.assertEqual(mr['metallicFactor'],0);self.assertEqual(mr['baseColorTexture']['texCoord'],1)
                self.assertIn('TEXCOORD_1',p['attributes']);self.assertEqual(m['normalTexture']['texCoord'],0)
                normal_idx=self.new['textures'][m['normalTexture']['index']]['source'];self.assertTrue(np.array_equal(np.asarray(image(self.a,normal_idx)),normal))
                rough_idx=self.new['textures'][mr['metallicRoughnessTexture']['index']]['source'];self.assertTrue(np.array_equal(np.asarray(image(self.a,rough_idx))[:,:,1],expected))
                idx=self.new['textures'][mr['baseColorTexture']['index']]['source'];albedo=np.asarray(image(self.a,idx));self.assertEqual(albedo.shape,(1024,2048,3));self.assertGreater(float(albedo.std()),1);used.add(idx)
        self.assertEqual(len(used),9)
        self.assertEqual(len(self.new['images']),14) # Nine consumed colour atlases, normal/roughness + three retained intermediary colours.
    def test_tangent_frame(self):
        tested=0
        for mesh in self.new['meshes']:
            for p in mesh['primitives']:
                m=self.new['materials'][p['material']]
                if 'normalTexture' not in m:continue
                at=p['attributes'];pos=np.array(self.a.accessor(at['POSITION'])[1]);uv=np.array(self.a.accessor(at['TEXCOORD_0'])[1]);ns=np.array(self.a.accessor(at['NORMAL'])[1]);ts=np.array(self.a.accessor(at['TANGENT'])[1]);ix=np.array(self.a.accessor(p['indices'])[1],int).reshape(-1,3)
                for tri in ix:
                    e=np.stack([pos[tri[1]]-pos[tri[0]],pos[tri[2]]-pos[tri[0]]]);duv=np.stack([uv[tri[1]]-uv[tri[0]],uv[tri[2]]-uv[tri[0]]]);tb=np.linalg.solve(duv,e)
                    for k in tri:
                        n=ns[k];t=ts[k];expected=tb[0]-n*np.dot(n,tb[0]);expected/=np.linalg.norm(expected)
                        self.assertAlmostEqual(float(np.linalg.norm(t[:3])),1,places=5);self.assertGreater(float(np.dot(expected,t[:3])),.9999)
                        self.assertGreater(float(np.dot(np.cross(n,t[:3]),tb[1])*t[3]),0);tested+=1
        self.assertEqual(tested,15120)
    def test_baselines_and_provenance(self):
        self.assertEqual(sha(BASE),'8913614de97f8cfb7acfbddb2db9b6fa16322b313d25966331f33ebee0ab68dc')
        baseline=json.loads((OUT/'protected-baseline.json').read_text(encoding='utf8'))
        changed=[p for p,h in baseline.items() if sha(Path(p))!=h]
        # Concurrent bank-portal writers are outside this production. Record drift,
        # never restore their bytes or count a preservation observation as art QA.
        observed=json.loads((OUT/'concurrent-preservation.json').read_text(encoding='utf8'))
        self.assertEqual(changed,observed['changed_unattributed'])
        self.assertFalse(any(Path(p).name in ('project.godot','HANDOFF.md','JOURNAL.md') for p in changed))
        for s in self.meta['material_sources'].values():self.assertEqual(sha(ROOT/s['path']),s['sha256'])
    def test_repeatability(self):
        repeated=OUT/'candidate-c-repeat/edificio_comercial_realismo.glb'
        self.assertTrue(repeated.is_file());self.assertEqual(sha(MODEL),sha(repeated))
if __name__=='__main__':unittest.main(verbosity=2)
