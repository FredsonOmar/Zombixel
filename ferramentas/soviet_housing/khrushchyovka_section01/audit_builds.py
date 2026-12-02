"""Offline build comparison and GLB geometry/resource integrity audit."""
from pathlib import Path
import hashlib,io,json
import numpy as np
from PIL import Image
import caps
from extract_section import UNIT
raw=UNIT/'raw'; a=raw/'build-a';b=raw/'build-b'
ma=json.loads((a/'manifest.json').read_text());mb=json.loads((b/'manifest.json').read_text());assert ma==mb
report={'outputs':{},'equal_builds':True,'source_sha256':ma['source_sha256']}
for name,digest in ma['outputs'].items():
    aa=(a/name).read_bytes();bb=(b/name).read_bytes();h=hashlib.sha256(aa).hexdigest();assert h==digest==hashlib.sha256(bb).hexdigest()
    doc,blob=caps._read(aa);tris=0;degenerate=0;bad_indices=0;bad_values=0
    for mesh in doc['meshes']:
        for p in mesh['primitives']:
            ind=caps._array(doc,blob,p['indices']).reshape(-1,3); attrs={k:caps._array(doc,blob,v) for k,v in p['attributes'].items()};pos=attrs['POSITION']
            bad_indices+=int((ind>=len(pos)).sum());assert not bad_indices
            for array in attrs.values():
                assert len(array)==len(pos);bad_values+=int((~np.isfinite(array)).sum())
            t=pos[ind].astype('f8');areas=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1);degenerate+=int((areas<1e-10).sum());tris+=len(ind)
    images=0
    for im in doc.get('images',[]):
        v=doc['bufferViews'][im['bufferView']];data=blob[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]
        with Image.open(io.BytesIO(data)) as img:img.load()
        images+=1
    report['outputs'][name]={'sha256':h,'triangles':tris,'zero_area':degenerate,'nonfinite_values':bad_values,'bad_indices':bad_indices,'decoded_images':images}
    assert not degenerate and not bad_values
report['passed']=True
(raw/'comparison-integrity.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf8')
print(json.dumps(report,indent=2))
