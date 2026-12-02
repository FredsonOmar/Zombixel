"""Tower-specific resource acceptance; no builds or engine launches."""
from pathlib import Path
import hashlib,importlib.util,json,unittest
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output/industrial-cooling-tower'
MODEL=ROOT/'assets/environment_3d/industrial_cooling_tower/torre_resfriamento.glb'
def module(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
resource=module('tower_resource',ROOT/'ferramentas/industrial_pipe_rack/validate.py')
geom=module('tower_geometry',ROOT/'ferramentas/industrial_cooling_tower/geometry.py')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
class TowerAcceptance(unittest.TestCase):
 def test_tower_canonical_resource(self):
  result=resource.check(MODEL);meta=json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf-8'))
  self.assertEqual(result['status'],'pass');self.assertEqual(result['sha256'],meta['sha256']);self.assertEqual(result['meshes'],15);self.assertEqual(len(result['images']),3);self.assertTrue(result['tangent_audit']['passed'])
 def test_current_geometry(self):
  result=geom.validate(geom.g.load_triangles(MODEL));self.assertTrue(result['ok'],result['errors']);self.assertEqual(result['measures']['cavity_samples'],25);self.assertEqual(result['measures']['open_gaps'],12)
 def test_two_builds_and_canonical_same_bytes(self):
  self.assertEqual(sha(OUT/'first-build.glb'),sha(OUT/'candidate.glb'));self.assertEqual(sha(MODEL),sha(OUT/'candidate.glb'))
 def test_sources_preserved(self):
  sources=json.loads((OUT/'sources.json').read_text(encoding='utf-8'));self.assertEqual(len(sources),3)
  for source in sources:self.assertEqual(sha(ROOT/source['path']),source['sha256'])
if __name__=='__main__':unittest.main(verbosity=2)
