"""Offline staged-asset and evidence checks; no engine required."""
import hashlib, json, unittest
from pathlib import Path
import validate
OUT=validate.OUT
class AssetTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls): cls.report=validate.check()
 def test_resource_and_geometry(self):
  r=self.report; self.assertEqual(r['status'],'pass'); self.assertEqual(r['meshes'],25); self.assertGreater(r['triangles'],0); self.assertEqual(r['tangent_corners'],r['triangles']*3); self.assertEqual(len(r['images']),3); self.assertTrue(r['geometry']['ok'])
 def test_six_racks_and_four_supports(self):
  m=self.report['geometry']['measurements']; self.assertEqual(len(m['posts']),4); self.assertEqual(len(m['racks']),6)
  for p in m['posts']: self.assertTrue(p['slab_contact'] and p['roof_support'])
  for r in m['racks']: self.assertTrue(all(r['feet']) and all(r['opening']) and not r['blockers'])
 def test_build_repeatability(self):
  a=(OUT/'build-first.sha256').read_text().split()[0]; b=(OUT/'build-second.sha256').read_text().split()[0]; self.assertEqual(a,b); self.assertEqual(a,self.report['sha256'])
 def test_reimported_render_evidence(self):
  r=json.loads((OUT/'render-report.json').read_text()); self.assertEqual(r['source_sha256'],self.report['sha256']); self.assertEqual(set(r['images']),{'entire','opposite','top','detail'})
  for name,digest in r['images'].items(): self.assertEqual(hashlib.sha256((OUT/(name+'.png')).read_bytes()).hexdigest(),digest)
if __name__=='__main__': unittest.main(verbosity=2)
