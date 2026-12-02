"""Merge resumed real renders by current GLB hash; never bind stale frames."""
from pathlib import Path
import hashlib,json
from PIL import Image
R=Path(__file__).resolve().parents[2];O=R/'output/structure-completion-batch/shelter';scope=json.loads((R/'ferramentas/structure_completion_batch/manifest.json').read_text());old=json.loads((O/'result.json').read_text());paths={(r['id'],r['state']):Path(r['glb']) for r in old['artifacts']};sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();current={k:sha(v) for k,v in paths.items()};frames={}
for p in sorted(O.glob('exact_*/manifest.json'),key=lambda p:p.stat().st_mtime):
 for r in json.loads(p.read_text())['renders']:
  key=(r['id'],r['state'])
  if r['model_sha256']!=current[key]:continue
  assert sha(Path(r['path']))==r['sha256']
  with Image.open(r['path']) as im:im.load()
  frames[(*key,r['view'])]=r
expected={(item['id'],state,view) for item in scope['items'] if item['group']=='shelter' for state in item['states'] for view in (['whole','back'] if item['id']=='rural_timber_fence' else ['whole'])};assert set(frames)==expected,(expected-set(frames),set(frames)-expected)
out=O/'exact_merged';out.mkdir(exist_ok=True);(out/'manifest.json').write_text(json.dumps({'status':'complete','renders':[frames[k] for k in sorted(frames)],'scope':'merged fresh renders; interrupted run plus post-only resume; all current hashes verified'},indent=2));print('MERGED',len(frames))
