"""Independent current-hash integrity, tangent and embedded-image decode audit."""
from pathlib import Path
import json,hashlib,io,struct,sys,importlib.util
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
def main():
 model=ROOT/'output/rural-poultry-coop/candidate.glb';raw=model.read_bytes();h=hashlib.sha256(raw).hexdigest()
 spec=importlib.util.spec_from_file_location('validator',ROOT/'ferramentas/soviet_housing/validate.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 a=m.Audit(model);base=a.run();assert not base['errors'],base
 sys.path.insert(0,str(ROOT/'ferramentas/structure_completion_batch'));from tangent_check import audit_tangent_basis
 tangents=audit_tangent_basis(a);assert tangents['passed'],tangents
 jlen=struct.unpack_from('<I',raw,12)[0];doc=json.loads(raw[20:20+jlen]);start=28+jlen
 images=[]
 for i,im in enumerate(doc.get('images',[])):
  v=doc['bufferViews'][im['bufferView']];data=raw[start+v.get('byteOffset',0):start+v.get('byteOffset',0)+v['byteLength']]
  image=Image.open(io.BytesIO(data));image.load();images.append({'index':i,'format':image.format,'size':image.size,'sha256':hashlib.sha256(data).hexdigest()})
 assert images
 report={'status':'PASS','sha256':h,'structural':base,'tangent_basis':tangents,'decoded_images':images,'limitations':['Not a full glTF schema validation','No engine import or runtime validation']}
 (ROOT/'output/rural-poultry-coop/current-audit.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8');print(json.dumps(report))
if __name__=='__main__':main()
