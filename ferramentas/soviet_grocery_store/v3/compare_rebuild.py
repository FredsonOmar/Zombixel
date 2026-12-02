"""Compare actual oriented exported triangles; never conflate order with shape."""
from pathlib import Path
import hashlib
import json
import sys
from collections import Counter
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
from validate import Audit
BASE=ROOT/'output/soviet-grocery-store/v3-reference-study'
a=Audit(BASE/'model-r3/soviet_grocery_store_v3.glb');b=Audit(BASE/'rebuild-final/soviet_grocery_store_v3.glb')
ra=a.run();rb=b.run()

def triangles(a):
    result=Counter()
    for mi,mesh in enumerate(a.doc['meshes']):
        for p in mesh['primitives']:
            attrs={s:a.accessor(i)[1] for s,i in sorted(p['attributes'].items())}
            ids=[x[0] for x in a.accessor(p['indices'])[1]]
            for start in range(0,len(ids),3):
                corners=[tuple((s,tuple(v[i])) for s,v in attrs.items()) for i in ids[start:start+3]]
                cyclic=min(tuple(corners[i:]+corners[:i]) for i in range(3))
                result[(mi,p['material'],cyclic)]+=1
    return result

def image_bytes(a):
    return [hashlib.sha256(a.view(x['bufferView'])[0]).hexdigest() for x in a.doc['images']]

changed=[]
for i in range(len(a.doc['accessors'])):
    if a.accessor(i)[1]!=b.accessor(i)[1]:changed.append(i)
report={'byte_identical':a.path.read_bytes()==b.path.read_bytes(),'same_JSON':a.doc==b.doc,'changed_accessors':changed,'exact_oriented_triangle_corner_attributes_equal':triangles(a)==triangles(b),'embedded_image_bytes_equal':image_bytes(a)==image_bytes(b),'both_structural_audits_clean':not ra['errors'] and not rb['errors'],'builder_sha256':hashlib.sha256((ROOT/'ferramentas/soviet_grocery_store/v3/build.py').read_bytes()).hexdigest()}
(BASE/'repeatability-diagnosis.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report))
assert report['same_JSON'] and report['exact_oriented_triangle_corner_attributes_equal'] and report['embedded_image_bytes_equal'] and report['both_structural_audits_clean']
