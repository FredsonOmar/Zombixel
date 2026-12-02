#!/usr/bin/env python3
"""Create only the 27 additive v15 storefront profile boxes, no engine required.

CLI: python author_profile_parts.py DEST; DEST must not already exist.
generate(dest: pathlib.Path) -> pathlib.Path returns DEST/raw_parts.glb.
Source bounds are Z-up; exported positions are glTF Y-up (x,z,-y).
"""
import argparse
import json
import struct
from pathlib import Path

MATERIALS = [
    {'name': 'V15_Bead_Aged_Gray', 'pbrMetallicRoughness': {'baseColorFactor': [.32,.33,.29,1], 'roughnessFactor': .68, 'metallicFactor': .12}},
    {'name': 'V15_Bead_Light_Gray', 'pbrMetallicRoughness': {'baseColorFactor': [.38,.39,.34,1], 'roughnessFactor': .65, 'metallicFactor': .12}},
]

def parts():
    result = []
    for i, (a,b) in enumerate(((-.52,1.53),(1.72,3.77),(3.96,6.01)), 1):
        c = (a+b)/2
        specs = [
          ('Layer1_Left', (a+.048,-3.455,1.355), (a+.063,-3.412,3.485),0),
          ('Layer1_Right',(b-.063,-3.455,1.355),(b-.048,-3.412,3.485),0),
          ('Layer1_Bottom',(a+.063,-3.455,1.355),(b-.063,-3.412,1.380),0),
          ('Layer1_Top',(a+.063,-3.455,3.460),(b-.063,-3.412,3.485),0),
          ('Layer2_Left',(a+.063,-3.438,1.380),(a+.072,-3.410,3.460),1),
          ('Layer2_Right',(b-.072,-3.438,1.380),(b-.063,-3.410,3.460),1),
          ('Layer2_Bottom',(a+.072,-3.438,1.380),(b-.072,-3.410,1.389),1),
          ('Layer2_Top',(a+.072,-3.438,3.451),(b-.072,-3.410,3.460),1),
          ('Center_Cap',(c-.013,-3.578,1.38),(c+.013,-3.568,3.46),1),
        ]
        for suffix, lo, hi, mat in specs:
            result.append({'name': f'V15_Opening_{i:02d}_{suffix}', 'category': 'center_cap' if suffix == 'Center_Cap' else 'glazing_bead', 'opening': i, 'bounds_source_z_up': {'min': list(lo), 'max': list(hi)}, 'material': MATERIALS[mat]['name'], 'material_index': mat})
    return result

def convert(p):
    return (p[0], p[2], -p[1])

def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])

def generate(dest: Path) -> Path:
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=False)
    data = bytearray()
    doc = {'asset': {'version':'2.0','generator':'V15 local additive profile generator'}, 'scene':0, 'scenes':[{'nodes':list(range(27))}], 'nodes':[], 'meshes':[], 'materials':MATERIALS, 'bufferViews':[], 'accessors':[]}
    def accessor(values, shape, component=5126, bounds=False):
        while len(data)%4: data.append(0)
        offset = len(data)
        fmt = '<' + ('f' if component == 5126 else 'H') * len(values[0])
        for v in values: data.extend(struct.pack(fmt,*v))
        view = len(doc['bufferViews'])
        doc['bufferViews'].append({'buffer':0,'byteOffset':offset,'byteLength':len(data)-offset})
        acc = {'bufferView':view,'componentType':component,'count':len(values),'type':shape}
        if bounds:
            # Record exact float32 positions, not pre-serialization doubles.
            packed = [struct.unpack(fmt,struct.pack(fmt,*v)) for v in values]
            acc['min'] = [min(v[j] for v in packed) for j in range(3)]
            acc['max'] = [max(v[j] for v in packed) for j in range(3)]
        doc['accessors'].append(acc)
        return len(doc['accessors'])-1
    # source face normal, U, V. cross(U,V) = normal, UV ranges 0..1.
    faces = [((1,0,0),(0,1,0),(0,0,1)),((-1,0,0),(0,-1,0),(0,0,1)),((0,1,0),(0,0,1),(1,0,0)),((0,-1,0),(0,0,-1),(1,0,0)),((0,0,1),(1,0,0),(0,1,0)),((0,0,-1),(-1,0,0),(0,1,0))]
    ledger = parts()
    for item in ledger:
        lo,hi = item['bounds_source_z_up']['min'],item['bounds_source_z_up']['max']
        positions=[]; normals=[]; tangents=[]; uvs=[]; indices=[]
        for n,u,v in faces:
            assert cross(u,v)==n
            base=[]
            for j in range(3):
                base.append((hi[j] if n[j]>0 else lo[j]) if n[j] else (lo[j] if u[j]>0 or v[j]>0 else hi[j]))
            du=sum((hi[j]-lo[j])*abs(u[j]) for j in range(3)); dv=sum((hi[j]-lo[j])*abs(v[j]) for j in range(3))
            for s,t in ((0,0),(1,0),(1,1),(0,1)):
                positions.append(convert(tuple(base[j]+s*du*u[j]+t*dv*v[j] for j in range(3))))
                normals.append(convert(n)); tangents.append((*convert(u),1)); uvs.append((s,t))
            k=len(positions)-4
            indices.extend((k,k+1,k+2,k,k+2,k+3))
        attrs={'POSITION':accessor(positions,'VEC3',bounds=True),'NORMAL':accessor(normals,'VEC3'),'TANGENT':accessor(tangents,'VEC4'),'TEXCOORD_0':accessor(uvs,'VEC2')}
        ind=accessor([(x,) for x in indices],'SCALAR',5123)
        doc['nodes'].append({'name':item['name'],'mesh':len(doc['meshes'])})
        doc['meshes'].append({'name':item['name'], 'primitives':[{'attributes':attrs,'indices':ind,'material':item['material_index'],'mode':4}]})
    doc['buffers']=[{'byteLength':len(data)}]
    js=json.dumps(doc,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('utf-8')
    js+=b' '*((-len(js))%4)
    data.extend(b'\0'*((-len(data))%4))
    glb=struct.pack('<4sII',b'glTF',2,12+8+len(js)+8+len(data))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(data),b'BIN\0')+data
    output=dest/'raw_parts.glb'
    output.write_bytes(glb)
    sidecar={'category':'additive_storefront_glazing_beads_and_center_caps','source_coordinate_system':'Z-up','export_coordinate_mapping':'(x,y,z) -> (x,z,-y)', 'parts':ledger, 'material_definitions':MATERIALS, 'expected_triangles':324, 'images':0}
    (dest/'parts.json').write_text(json.dumps(sidecar,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    return output

if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dest',type=Path)
    print(generate(parser.parse_args().dest))
