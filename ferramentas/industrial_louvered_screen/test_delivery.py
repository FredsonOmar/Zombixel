"""Verify the published static louver panel and supplemental candidate mutations."""
import copy,hashlib,importlib.util,json,unittest
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent;OUT=ROOT/'output/industrial-louvered-screen';REV=OUT/'rebuilds/final-parent';MODEL=ROOT/'assets/environment_3d/industrial_louvered_screen/painel_venezianas.glb'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def load(name,p):
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
class DeliveryChecks(unittest.TestCase):
 def test_current_canonical_and_independent_audit(self):
  audit=load('louver_delivery_audit',HERE/'complete_audit.py');r=audit.audit(MODEL)
  self.assertTrue(r['passed'],r['errors']);self.assertEqual(r['sha256'],sha(MODEL));self.assertEqual(r['attribute_corners'],468);self.assertTrue(all(v['passed'] for v in r['checks']));self.assertTrue(all(r['supplement_controls'].values()))
 def test_gap_observer_rejects_actual_candidate_obstruction(self):
  m=load('louver_delivery_gaps',HERE/'complete_audit.py');c=read(HERE/'contract.json');a=m.a
  _,objects,_=a.read_model(MODEL,a.np.asarray(c['world_from_gltf'],float))
  for gap in c['gaps']:
   probe=a.box(gap['min'],gap['max'])
   clear=lambda scene:not any(a.sat.sat(probe,ts)['penetrates'] for ts in scene.values())
   self.assertTrue(clear(objects));blocked=dict(objects,obstruction=probe);self.assertFalse(clear(blocked))
   shifted=[t+a.np.array([3,0,0]) for t in probe];self.assertTrue(clear(dict(objects,obstruction=shifted)))
 def test_two_fresh_builds_recipe_stability_and_publication(self):
  r=read(REV/'receipt.json');self.assertTrue(r['passed']);self.assertEqual(len(r['runs']),4);self.assertTrue(all(x['exit_code']==0 for x in r['runs']));self.assertEqual(len(r['snapshots']),3);self.assertEqual(r['snapshots'][0],r['snapshots'][1]);self.assertEqual(r['snapshots'][1],r['snapshots'][2])
  for snap in r['snapshots']:
   for p,h in snap.items():self.assertEqual(sha(ROOT/p),h,p)
  for row in r['models']:self.assertEqual(sha(ROOT/row['path']),sha(MODEL))
  p=read(OUT/'publication.json');self.assertTrue(p['passed']);self.assertEqual(p['sha256'],sha(MODEL));self.assertEqual(p['publisher_sha256'],sha(HERE/'publish.py'))
  for v in p['outputs']:self.assertEqual(sha(ROOT/v['path']),v['sha256'])
 def test_all_three_final_reimported_renders(self):
  r=read(OUT/'render-final/manifest.json');self.assertEqual(r['sha256'],sha(MODEL));self.assertEqual(r['recipe_sha256'],sha(HERE/'render.py'));self.assertEqual({p['name'] for p in r['images']},{'geral','verso','encaixe'})
  for row in r['images']:
   p=ROOT/row['file'];self.assertEqual(sha(p),row['sha256'])
   with Image.open(p) as im:im.load();self.assertEqual(im.size,(1200,1000))
 def test_real_launcher_interactions_cleanup_and_exact_pixels(self):
  r=read(HERE/'runtime/browser-validation.json');self.assertEqual(r['sha256'],sha(MODEL));self.assertEqual(r['adapter_sha256'],sha(HERE/'review.py'));self.assertTrue(r['orbit'] and r['zoom'] and r['reset_framing']);self.assertEqual(r['errors'],[]);self.assertEqual([p['mode'] for p in r['results']],['close','crash','unchanged-reopen'])
  for row in r['results']:self.assertEqual(row['launcher_exit'],0);self.assertTrue(row['listener_closed'] and row['supervisor_closed'] and row['browser_closed'])
  self.assertEqual(len(r['results'][0]['views']),4);self.assertTrue(all(p['inside'] and p['corners']==104 for p in r['results'][0]['views']))
  for name,h in r['artifacts'].items():
   p=HERE/'runtime'/name;self.assertEqual(sha(p),h)
   with Image.open(p) as im:im.load();self.assertEqual(im.size,(1200,820))
 def test_publication_recipe_negative_controls_read_only(self):
  p=load('louver_publisher_gate_tests',HERE/'publish.py');model,d=p.gate();self.assertEqual(d,sha(MODEL))
  bad=read(HERE/'ownership.json');bad['owner']='foreign'
  with self.assertRaises(ValueError):p.gate(claim=bad)
  for missing in [None,'ferramentas/industrial_louvered_screen/complete_audit.py']:
   r=read(REV/'receipt.json')
   if missing is None:r['snapshots']=[{},{},{}]
   else:
    for snap in r['snapshots']:snap.pop(missing)
   with self.assertRaises(ValueError):p.gate(receipt=r)
 def test_viewer_reuses_actual_model_and_rejects_wrong_owner(self):
  from unittest.mock import patch
  v=load('louver_delivery_viewer',HERE/'review.py');routes,r=v.prepare();self.assertEqual(routes['/asset.glb'][0],MODEL.read_bytes());self.assertEqual(r['sha256'],sha(MODEL));self.assertNotIn(b'base64,',routes['/'][0]);bad=read(HERE/'ownership.json');bad['owner']='foreign'
  with patch.object(v.json,'loads',return_value=bad):
   with self.assertRaises(ValueError):v.prepare()
if __name__=='__main__':unittest.main(verbosity=2)
