"""Evidence reconciliation only; deliberately fails while geometric gates are missing."""
import json,hashlib,sys
from pathlib import Path
R=Path(__file__).resolve().parents[2]; O=R/'output/campground-canvas-ridge-tent'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
a=O/'tent_a.glb'; b=O/'tent_b.glb'; audit=json.loads((O/'audit-candidate.json').read_text()); renders=json.loads((O/'render-manifest.json').read_text())
h=sha(a); issues=['Full oblique interface coverage and volumetric intersection audit absent','Doorway clearance volume and local negative controls not gated','Visual detail has cropped roof and visible gaps at sloped front edges; frame-to-roof attachment not established','Independent visual approval and engine integration absent']
checks={'byte_identical':h==sha(b),'audit_bound':audit['sha256']==h and audit['passed'],'renders_bound':renders['source_sha256']==h and all(sha(O/v['file'])==v['sha256'] for v in renders['views'].values()),'complete_geometry_audit':False,'visual_detail_satisfactory':False}
r={'passed':all(checks.values()),'sha256':h,'checks':checks,'issues':issues,'render_sha256':{k:v['sha256'] for k,v in renders['views'].items()}}
p=O/'completion-report.json'; p.write_text(json.dumps(r,indent=2,ensure_ascii=False)+'\n',encoding='utf8'); print(json.dumps(r,indent=2,ensure_ascii=False));sys.exit(0 if r['passed'] else 1)
