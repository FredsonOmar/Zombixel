"""Emit revised source triangle classifications without touching original map."""
import json,hashlib
from pathlib import Path
import numpy as np
import caps
from extract_section import UNIT, LO, HI
claim=json.loads((UNIT/'claim.json').read_text());data=Path(claim['source_model']).read_bytes();assert hashlib.sha256(data).hexdigest()==claim['source_sha256'];doc,blob=caps._read(data)
rows=[];totals={'inside':0,'outside':0,'crossing':0}
for ni,node in enumerate(doc['nodes']):
    if 'mesh' not in node:continue
    for pi,p in enumerate(doc['meshes'][node['mesh']]['primitives']):
        idx=caps._array(doc,blob,p['indices']).reshape(-1,3);x=caps._array(doc,blob,p['attributes']['POSITION'])[idx][:,:,0].astype('f8')
        inside=(x>=LO).all(axis=1)&(x<=HI).all(axis=1);outside=(x<LO).all(axis=1)|(x>HI).all(axis=1);cross=~(inside|outside)
        groups={k:np.flatnonzero(v).tolist() for k,v in [('inside',inside),('outside',outside),('crossing',cross)]}
        for k,v in groups.items():totals[k]+=len(v)
        rows.append({'node':ni,'mesh':node['mesh'],'primitive':pi,'groups':groups})
out={'schema':'resolved-triangle-cut-map-v1','source_sha256':claim['source_sha256'],'planes_source':[LO,HI],'translation_x':.15,'counts':totals,'primitives':rows}
path=UNIT/'raw'/'cut-map-resolved.json'
with path.open('x',encoding='utf8') as f:json.dump(out,f,separators=(',',':'))
print(totals)
