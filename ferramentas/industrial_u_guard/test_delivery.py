"""Final canonical U guard checks; static geometry and resource viewer only."""
import hashlib,importlib.util,json,subprocess,sys,unittest
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent;OUT=ROOT/'output/industrial-u-guard';MODEL=ROOT/'assets/environment_3d/industrial_u_guard/defensa_u.glb'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def load(name,p):
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
class DeliveryChecks(unittest.TestCase):
 def test_canonical_actual_geometric_audit_and_controls(self):
  r=read(OUT/'audits/parent-canonical.json');self.assertTrue(r['passed'],r['errors']);self.assertEqual(r['sha256'],sha(MODEL));self.assertEqual(r['errors'],[]);self.assertEqual(r['instances'],5);self.assertEqual(r['attribute_corners'],180);self.assertEqual(r['pairs_checked'],10);self.assertEqual(len(r['joint_areas']),4);self.assertTrue(all(r['controls'].values()));self.assertEqual(r['opening_hits'],{})
  self.assertEqual(r['audit_sha256'],sha(HERE/'audit.py'));self.assertEqual(r['helper_sha256'],sha(ROOT/'ferramentas/workshop_interior/test_assets.py'))
  a=load('u_guard_direct_geometry',HERE/'audit.py');reader,objects,attrs,_,_=a.load(MODEL);self.assertEqual(attrs,[]);self.assertEqual(a.geometry(objects)[0],[]);self.assertEqual(a.opening(objects),{})
 def test_two_fresh_rebuilds_and_unchanged_required_inputs(self):
  r=read(OUT/'builds/build-repeatability.json');self.assertTrue(r['stable'] and r['identical']);self.assertEqual(r['before'],r['between']);self.assertEqual(r['between'],r['after']);self.assertEqual(len(r['runs']),2);self.assertTrue(all(x['exit']==0 for x in r['runs']))
  p=load('u_guard_dependency_policy',HERE/'publish.py');p.verify_deps(r['after'],p.BUILD_DEPS)
  for name in ('build03','build04'):self.assertEqual(sha(OUT/'builds'/name/'defensa_u.glb'),sha(MODEL))
 def test_publisher_gates_and_immutable_publication(self):
  p=load('u_guard_publisher_tests',HERE/'publish.py');self.assertEqual(p.validate(OUT/'audits/audit05.json',OUT/'audits/audit05-run.json',OUT/'renders/attempt01/manifest.json',OUT/'renders/attempt01/visual-review-adapted.json')[1],sha(MODEL))
  with self.assertRaises(ValueError):p.claim({'asset_id':'industrial_u_guard','owner':'foreign'})
  with self.assertRaises(ValueError):p.normalize({},p.BUILD_DEPS)
  receipt=read(OUT/'publication.json');self.assertTrue(receipt['passed']);self.assertEqual(receipt['sha256'],sha(MODEL));self.assertEqual(receipt['sidecar_sha256'],sha(MODEL.with_suffix('.asset.json')));self.assertEqual(receipt['publisher_sha256'],sha(HERE/'publish.py'))
 def test_three_reimported_renders_exact_hashes_decode(self):
  folder=OUT/'renders/attempt01';m=read(folder/'manifest.json');self.assertEqual(m['sha256'],sha(MODEL));self.assertEqual(m['recipe_sha256'],sha(HERE/'render_staging.py'));self.assertEqual(set(m['images']),{'hero.png','reverse.png','detail.png'})
  for name,row in m['images'].items():
   file=folder/name;self.assertEqual(sha(file),row['sha256'])
   with Image.open(file) as im:im.load();self.assertEqual(im.size,(1100,850))
 def test_actual_final_browser_and_cleanup(self):
  r=read(OUT/'viewer/browser-validation.json');self.assertEqual(r['sha256'],sha(MODEL));self.assertEqual(r['adapter_sha256'],sha(HERE/'review.py'));self.assertEqual(r['errors'],[]);self.assertTrue(r['orbit'] and r['zoom'] and r['reset_framing']);self.assertEqual([x['mode'] for x in r['results']],['close','crash','unchanged-reopen'])
  for row in r['results']:self.assertEqual(row['launcher_exit'],0);self.assertTrue(row['listener_closed'] and row['browser_closed'] and row['supervisor_closed'])
  self.assertEqual(len(r['results'][0]['views']),4);self.assertTrue(all(x['inside'] and x['corners']==40 for x in r['results'][0]['views']))
  for name,h in r['artifacts'].items():
   f=OUT/'viewer'/name;self.assertEqual(sha(f),h)
   with Image.open(f) as im:im.load();self.assertEqual(im.size,(1200,820))
 def test_shadow_correction_preserved_old_adapter_evidence_and_model(self):
  rows=read(OUT/'pre-shadow-adjustment/manifest.json');self.assertEqual(len(rows),6)
  for row in rows:self.assertEqual(sha(ROOT/row['archive']),row['sha256'])
  prior=read(OUT/'pre-shadow-adjustment/browser-validation.json');self.assertEqual(prior['sha256'],sha(MODEL))
  self.assertNotEqual(prior['adapter_sha256'],sha(HERE/'review.py'))
  viewer=load('u_guard_shadow_policy',HERE/'review.py');routes,meta=viewer.prepare();runtime=routes['/ui/viewer.js'][0]
  self.assertIn(b'n.receiveShadow=true',runtime);self.assertIn(b'key.shadow.camera.far=lightDistance+radius*3',runtime);self.assertEqual(routes['/asset.glb'][0],MODEL.read_bytes());self.assertNotIn(b'base64,',routes['/'][0])
if __name__=='__main__':unittest.main(verbosity=2)
