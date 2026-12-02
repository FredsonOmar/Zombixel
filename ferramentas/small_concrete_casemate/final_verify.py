"""Verify staged evidence only; no publication, engine or human approval."""
import hashlib,json,sys
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]; OUT=ROOT/'output/small-concrete-casemate'
R=OUT/'render-b61b4865eb454442995ecd7708df574b'; report=OUT/'completion-report.json'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text(encoding='utf8'))
def main():
 if report.exists():raise FileExistsError(report)
 a=OUT/'casemate_a.glb';b=OUT/'casemate_b.glb'; audit=load(OUT/'audit-geometry.json');build=load(OUT/'build-receipt.json'); render=load(R/'manifest.json'); errors=[]
 def require(cond,msg):
  if not cond:errors.append(msg)
 h=sha(a);require(sha(b)==h,'GLB pair differs');require(audit['passed'] and audit['sha256']==h,'audit mismatch/failure')
 require(build['before']==build['between']==build['after'],'recipe snapshots differ');require(all(x['exit_code']==0 and x['sha256']==h for x in build['runs']) and len(build['runs'])==2,'build failure')
 for path,digest in build['after'].items():require(sha(Path(path))==digest,'build input changed: '+path)
 require(render['model_sha256']==h and render['renderer_sha256']==sha(ROOT/'ferramentas/small_concrete_casemate/render.py'),'render input mismatch')
 require(set(render['images'])=={'whole','opposite','top','detail'},'views missing')
 image_data={}
 for name,info in render['images'].items():
  path=R/info['file']; require(sha(path)==info['sha256'],'image hash mismatch '+name)
  with Image.open(path) as im:
   im.load(); rgba=im.convert('RGBA'); alpha=rgba.getchannel('A'); bb=alpha.getbbox(); require(rgba.size==(1100,1100) and bb is not None,'invalid image '+name); image_data[name]={'sha256':sha(path),'alpha_bbox':bb,'dimensions':rgba.size}
 result={'passed':not errors,'errors':errors,'sha256':h,'resources_geometry_render_only':True,'human_appearance_approved':False,'engine_integration':False,'triangles':audit['triangles'],'meshes':audit['meshes'],'interfaces':len(audit['interfaces']),'image_data':image_data,'visual_review':'Agent inspected four PNGs. Flat analytic material; whole and opposite openings low contrast. User artistic approval pending.','limitations':['No structural, ballistic, safety, accessibility or shelter certification.','No Godot import, runtime, collisions, or gameplay tested.','The preview uses analytic untextured matte material.']}
 with report.open('x',encoding='utf8') as f:json.dump(result,f,indent=2,allow_nan=False)
 print(json.dumps(result,indent=2));return 0 if result['passed'] else 1
if __name__=='__main__':sys.exit(main())
