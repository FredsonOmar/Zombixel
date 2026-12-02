"""Focused export/determinism checks; not gameplay or structural certification."""
from pathlib import Path
import hashlib, importlib.util, json, sys, unittest
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output/commercial-office-tower'
MODEL=OUT/'staging/v2-g/commercial_office_tower.glb'
REPEAT=OUT/'staging/v2-h-repeat/commercial_office_tower.glb'
spec=importlib.util.spec_from_file_location('tower_audit',ROOT/'ferramentas/fuel_station/validate.py')
audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

class TowerChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a=audit.Audit(MODEL);cls.result=cls.a.run();cls.doc=cls.a.doc
        cls.meta=json.loads(MODEL.with_name('inventory.json').read_text(encoding='utf8'))
    def test_resources(self):
        self.assertEqual(self.result['errors'],[]);self.assertEqual(self.result['warnings'],[])
        self.assertEqual(self.result['statistics']['degenerate_triangles'],0)
    def test_repeatability(self):self.assertEqual(sha(MODEL),sha(REPEAT));self.assertEqual(sha(MODEL),self.meta['sha256'])
    def test_floor_inventory(self):
        names=[n['name'] for n in self.doc['nodes']]
        actual={n.split('_')[1] for n in names if n.startswith('Floor_')}
        self.assertEqual(actual,{f'{i:02}' for i in range(30)})
        self.assertEqual(self.meta['floor_elevations'],[0]+[6+(i-1)*3.6 for i in range(1,30)])
        self.assertEqual(self.meta['roof_elevation'],110.4)
    def test_door_pairs(self):
        red=[n for n in self.doc['nodes'] if n['name'].endswith('_Red')]
        self.assertEqual(len(red),31) # Thirty floor pairs plus roof arrival pair.
        for node in red:
            ps=[]
            for primitive in self.doc['meshes'][node['mesh']]['primitives']:ps+=self.a.accessor(primitive['attributes']['POSITION'])[1]
            xs=[p[0] for p in ps]
            self.assertTrue(all(abs(x+9.99)<.2 or abs(x+8.01)<.2 for x in xs))
    def test_material_and_portability(self):
        glass=next(m for m in self.doc['materials'] if m['name']=='Glass')
        self.assertEqual(glass['alphaMode'],'BLEND');self.assertAlmostEqual(glass['pbrMetallicRoughness']['baseColorFactor'][3],.68,places=5)
        self.assertEqual(len(self.doc.get('images',[])),0)
        self.assertFalse(self.doc.get('extensionsRequired'))
    def test_reference_bytes(self):
        refs=json.loads((ROOT/'references/commercial_office_tower/provenance.json').read_text(encoding='utf8'))
        self.assertEqual(len(refs),5)
        for ref in refs:self.assertEqual(sha(Path(ref['path'])),ref['sha256'])
    def test_no_gameplay_changes(self):
        baseline=json.loads((OUT/'protected-baseline.json').read_text(encoding='utf8'))
        changed=[p for p,digest in baseline.items() if not (ROOT/p).is_file() or sha(ROOT/p)!=digest]
        (OUT/'preservation-result.json').write_text(json.dumps({'count':len(baseline),'unchanged':len(baseline)-len(changed),'changed':changed},indent=2),encoding='utf8')
        self.assertEqual(changed,[])

if __name__=='__main__':unittest.main(verbosity=2)
