"""Assert actual wood PBR bindings and bounded source UVs on all components."""
import sys,json,hashlib,importlib.util
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def inspect(path):
    spec=importlib.util.spec_from_file_location('compost_pbr_parser',ROOT/'ferramentas/fuel_station/validate.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    a=m.Audit(path);resource=a.run();errors=list(resource['errors'])+list(resource['warnings']);doc=a.doc;wood=cap=0
    for mesh in doc.get('meshes',[]):
        for p in mesh['primitives']:
            if 'material' not in p:errors.append('primitive has no PBR material');continue
            mat=doc['materials'][p['material']];pbr=mat.get('pbrMetallicRoughness',{})
            wood+=1
            for key in ('baseColorTexture','metallicRoughnessTexture'):
                if key not in pbr:errors.append('missing wood PBR slot '+key)
            if 'normalTexture' not in mat:errors.append('missing wood normal map')
            if any(t.get('texCoord',0)!=0 for t in list(pbr.values())+[mat.get('normalTexture',{})] if isinstance(t,dict)):errors.append('unexpected UV binding')
            if 'TEXCOORD_0' in p['attributes']:
                uv=a.accessor(p['attributes']['TEXCOORD_0'])[1]
                # glTF flips V; the inspected source band .68..72 becomes .28..32.
                if any(not(.28-1e-5<=v[1]<=.32+1e-5) for v in uv):errors.append('UV left inspected board interior')
                if any(not(.12-1e-5<=v[0]<=.88+1e-5) for v in uv):errors.append('wood U wraps outside selected longitudinal interior')
    if (wood,cap)!=(26,0):errors.append('wrong wood component inventory')
    if len(doc.get('images',[]))!=3:errors.append('must embed three wood maps')
    return {'passed':not errors,'errors':errors,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'materials':len(doc.get('materials',[])),'images':len(doc.get('images',[])),'wood_components':wood,'analytical_components':cap}
if __name__=='__main__':
    r=inspect(Path(sys.argv[1]));print(json.dumps(r));sys.exit(0 if r['passed'] else 1)
