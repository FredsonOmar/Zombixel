"""Inspect actual exported PBR and the UV channel bound to normal mapping."""
import sys,json,hashlib,importlib.util
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def inspect(path):
    spec=importlib.util.spec_from_file_location('barrier_pbr_parser',ROOT/'ferramentas/fuel_station/validate.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    a=m.Audit(path);resource=a.run();errors=list(resource['errors'])+list(resource['warnings']);doc=a.doc
    for mesh in doc.get('meshes',[]):
        for p in mesh['primitives']:
            if 'material' not in p:errors.append('primitive has no PBR material');continue
            mat=doc['materials'][p['material']];pbr=mat.get('pbrMetallicRoughness',{})
            for key in ('baseColorTexture','metallicRoughnessTexture'):
                if key not in pbr:errors.append('missing PBR slot '+key)
            if 'normalTexture' not in mat:errors.append('missing normal map')
            if any(t.get('texCoord',0)!=0 for t in list(pbr.values())+[mat.get('normalTexture',{})] if isinstance(t,dict)):errors.append('unexpected UV binding')
    if len(doc.get('images',[]))!=3:errors.append('must embed three real concrete maps')
    return {'passed':not errors,'errors':errors,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'materials':len(doc.get('materials',[])),'images':len(doc.get('images',[]))}
if __name__=='__main__':
    r=inspect(Path(sys.argv[1]));print(json.dumps(r));sys.exit(0 if r['passed'] else 1)
