"""Actual GLB resources, proven W-only byte change and fresh-build receipts."""
from pathlib import Path
import hashlib,importlib.util,json,os,struct,unittest
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent;STAGE=ROOT/'output/rural-hand-pump/staging'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(name,p):
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
class Resources(unittest.TestCase):
    def test_actual_resources(self):
        p=Path(os.environ.get('PUMP_RESOURCE_INPUT',str(STAGE/'final-pair-b.glb')))
        r=load('pump_resources_test',HERE/'check_resource.py').inspect(p)
        self.assertTrue(r['passed'],r['additional_errors']);self.assertEqual(r['normal_winding']['corners'],708);self.assertEqual(len(r['analytical_materials']),4)
    def test_all_bytes_outside_proven_w_are_equal(self):
        parser=load('pump_w_parser',ROOT/'ferramentas/fuel_station/validate.py');p=STAGE/'raw-build-b.glb';a=parser.Audit(p);r=a.run();self.assertEqual(r['errors'],[])
        raw=p.read_bytes();final=(STAGE/'final-pair-b.glb').read_bytes();self.assertEqual(len(raw),len(final));allowed=set();base=28+struct.unpack_from('<I',raw,12)[0]
        for mesh in a.doc['meshes']:
            for prim in mesh['primitives']:
                acc=a.doc['accessors'][prim['attributes']['TANGENT']];v=a.doc['bufferViews'][acc['bufferView']]
                for j in range(acc['count']):
                    offset=base+v.get('byteOffset',0)+acc.get('byteOffset',0)+j*v.get('byteStride',16)+12
                    self.assertEqual(struct.unpack_from('<f',raw,offset)[0],-struct.unpack_from('<f',final,offset)[0]);allowed.update(range(offset,offset+4))
        changed={i for i,(x,y) in enumerate(zip(raw,final)) if x!=y};self.assertTrue(changed);self.assertLessEqual(changed,allowed)
    def test_guarded_correction_idempotent(self):
        for suffix in ('a','b'):self.assertEqual(sha(STAGE/f'final-pair-{suffix}.glb'),sha(STAGE/f'idempotent-{suffix}.glb'))
    def test_fresh_pair_and_required_dependencies(self):
        r=json.loads((STAGE.parent/'repeatability.json').read_text(encoding='utf8'));self.assertTrue(r['identical']);self.assertEqual(len(r['runs']),2);self.assertEqual(r['sources'],[])
        for path in ('ferramentas/rural_hand_pump/build.py','ferramentas/rural_hand_pump/build_pair.py','ferramentas/rural_hand_pump/check_resource.py','ferramentas/rural_fence_stile/build_all.py','ferramentas/fuel_station/validate.py','ferramentas/structure_completion_batch/tangent_check.py'):self.assertIn(path,r['dependencies'])
        for p,h in r['dependencies'].items():self.assertEqual(sha(ROOT/p),h)
        for row in r['runs']:self.assertEqual(row['exit_code'],0);self.assertEqual(sha(ROOT/row['file']),r['sha256'])
if __name__=='__main__':unittest.main(verbosity=2)
