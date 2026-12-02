"""Deterministic local reference-led balcony infills and source04 shell."""
from pathlib import Path
import copy
import hashlib
import json
import struct
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
UNIT = ROOT / 'output/soviet-housing-video-exterior/review-65/balcony-variants06'
sys.path.insert(0, str(ROOT / 'ferramentas/soviet_housing/khrushchyovka_section01'))
import caps


def digest(data):
    return hashlib.sha256(data).hexdigest()


def glb(doc, binary):
    text = json.dumps(doc, separators=(',', ':'), allow_nan=False).encode()
    text += b' ' * (-len(text) % 4)
    binary = bytes(binary) + b'\0' * (-len(binary) % 4)
    return struct.pack('<III', 0x46546c67, 2, 28 + len(text) + len(binary)) + struct.pack('<II', len(text), 0x4e4f534a) + text + struct.pack('<II', len(binary), 0x004e4942) + binary


def make_variant(style):
    doc = {'asset': {'version': '2.0', 'generator': 'local balcony variants06'}, 'scene': 0, 'scenes': [{'nodes': []}], 'nodes': [], 'meshes': [], 'materials': [], 'buffers': [{'byteLength': 0}], 'bufferViews': [], 'accessors': []}
    blob = bytearray()
    def mat(name, color, rough=.75, metallic=0, blend=False):
        value = {'name': name, 'pbrMetallicRoughness': {'baseColorFactor': color, 'metallicFactor': metallic, 'roughnessFactor': rough}}
        if blend:
            value.update(alphaMode='BLEND', doubleSided=True)
        doc['materials'].append(value)
        return len(doc['materials']) - 1
    frame = mat('frame', [.37,.38,.37,1] if style == 'glazed_aged' else ([.10,.11,.11,1] if style == 'open_rail' else [.75,.75,.69,1]), .7, .15 if style == 'open_rail' else 0)
    panel = mat('lower_panel', [.63,.55,.37,1] if style == 'open_rail' else ([.49,.42,.32,1] if style == 'glazed_aged' else [.68,.68,.61,1]))
    seam = mat('panel_seams', [.31,.28,.24,1] if style == 'glazed_aged' else [.53,.54,.50,1])
    glass = mat('glass_blue_gray', [.48,.60,.64,.26], .18, 0, True)
    def append(values, kind):
        values = np.asarray(values, dtype='<u4' if kind == 'SCALAR' else '<f4')
        blob.extend(b'\0' * (-len(blob) % 4))
        view = len(doc['bufferViews'])
        doc['bufferViews'].append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': values.nbytes, 'target': 34963 if kind == 'SCALAR' else 34962})
        blob.extend(values.tobytes())
        accessor = {'bufferView': view, 'componentType': 5125 if kind == 'SCALAR' else 5126, 'count': len(values), 'type': kind}
        if kind == 'VEC3':
            accessor.update(min=values.min(0).tolist(), max=values.max(0).tolist())
        doc['accessors'].append(accessor)
        return len(doc['accessors']) - 1
    def box(name, bounds, material):
        x0,y0,z0,x1,y1,z1 = bounds
        assert min(x1-x0,y1-y0,z1-z0) > 0
        faces = [([(x1,y0,z0),(x1,y1,z0),(x1,y1,z1),(x1,y0,z1)],(1,0,0)), ([(x0,y0,z1),(x0,y1,z1),(x0,y1,z0),(x0,y0,z0)],(-1,0,0)), ([(x0,y1,z0),(x0,y1,z1),(x1,y1,z1),(x1,y1,z0)],(0,1,0)), ([(x0,y0,z1),(x0,y0,z0),(x1,y0,z0),(x1,y0,z1)],(0,-1,0)), ([(x1,y0,z1),(x1,y1,z1),(x0,y1,z1),(x0,y0,z1)],(0,0,1)), ([(x0,y0,z0),(x0,y1,z0),(x1,y1,z0),(x1,y0,z0)],(0,0,-1))]
        positions,normals,tangents,uvs,indices = [],[],[],[],[]
        for vertices, normal in faces:
            start = len(positions); xyz = np.asarray(vertices, dtype=float)
            positions.extend(vertices); normals.extend([normal]*4)
            axes = (2,1) if normal[0] else ((0,2) if normal[1] else (0,1))
            uv = xyz[:, axes]; uvs.extend(uv)
            e1,e2 = xyz[1]-xyz[0],xyz[2]-xyz[0]; d1,d2 = uv[1]-uv[0],uv[2]-uv[0]
            det = d1[0]*d2[1]-d1[1]*d2[0]
            t = (e1*d2[1]-e2*d1[1])/det; b = (e2*d1[0]-e1*d2[0])/det
            t /= np.linalg.norm(t); w = 1.0 if np.dot(np.cross(normal,t),b)>0 else -1.0
            tangents.extend([list(t)+[w]]*4); indices.extend([start,start+1,start+2,start,start+2,start+3])
        primitive = {'attributes': {'POSITION': append(positions,'VEC3'), 'NORMAL': append(normals,'VEC3'), 'TANGENT': append(tangents,'VEC4'), 'TEXCOORD_0': append(uvs,'VEC2')}, 'indices': append(indices,'SCALAR'), 'material': material}
        doc['meshes'].append({'name':name,'primitives':[primitive]})
        doc['nodes'].append({'name':name,'mesh':len(doc['meshes'])-1})
        doc['scenes'][0]['nodes'].append(len(doc['nodes'])-1)
    # Front and side lower cladding, independent of original slab and cap.
    lower_top = .94 if style == 'open_rail' else .85
    box('lower_front',(-1.07,.18,5.30,1.07,lower_top,5.33),panel)
    for s in (-1,1):
        x=s*1.09
        box('lower_side_'+str(s),(x-.02,.18,4.51,x+.02,lower_top,5.31),panel)
    if style == 'open_rail':
        for x in (-1.1,-.55,0,.55,1.1):
            box('guard_post_'+str(x),(x-.018,.18,5.30,x+.018,1.15,5.34),frame)
        box('guard_top',(-1.12,1.12,5.29,1.12,1.16,5.35),frame)
        for s in (-1,1):
            x=s*1.1
            box('side_guard_'+str(s),(x-.02,1.12,4.51,x+.02,1.16,5.32),frame)
            box('wall_post_'+str(s),(x-.02,.18,4.51,x+.02,1.15,4.55),frame)
    else:
        n = 3 if style == 'glazed_smooth' else 4
        thick = .022 if style == 'glazed_aged' else .032
        for j in range(n):
            left=-1.1+2.2*j/n; right=-1.1+2.2*(j+1)/n
            box('front_glass_'+str(j),(left+thick,.88,5.305,right-thick,2.52,5.32),glass)
        for j in range(n+1):
            x=-1.1+2.2*j/n
            box('front_mullion_'+str(j),(x-thick,.85,5.29,x+thick,2.55,5.35),frame)
        for y in (.85,2.50):
            box('front_horizontal_'+str(y),(-1.1,y,5.29,1.1,y+.05,5.35),frame)
        for s in (-1,1):
            x=s*1.1
            box('side_glass_'+str(s),(x-.009,.88,4.55,x+.009,2.52,5.28),glass)
            for y in (.85,2.50):
                box('side_frame_'+str(s)+'_'+str(y),(x-thick,y,4.51,x+thick,y+.05,5.32),frame)
            box('side_wall_post_'+str(s),(x-thick,.85,4.51,x+thick,2.55,4.56),frame)
        if style == 'glazed_smooth':
            for j in range(n):
                left=-1.1+2.2*j/n; right=-1.1+2.2*(j+1)/n
                for x in (left+.065,right-.065):
                    box('sash_'+str(j)+'_'+str(x),(x-.010,.91,5.321,x+.010,2.49,5.34),frame)
        if style == 'glazed_siding':
            for j in range(8):
                y=.23+j*.075
                box('rib_front_'+str(j),(-1.07,y,5.331,1.07,y+.018,5.35),seam)
                for s in (-1,1):
                    x=s*1.11
                    box('rib_side_'+str(j)+'_'+str(s),(x-.009,y,4.53,x+.009,y+.018,5.31),seam)
        if style == 'glazed_aged':
            for x in (-.71,0,.71):
                box('lower_joint_'+str(x),(x-.008,.21,5.331,x+.008,.82,5.34),seam)
            box('lower_horiz_joint',(-1.04,.49,5.331,1.04,.504,5.34),seam)
    doc['buffers'][0]['byteLength'] = len(blob)
    return glb(doc, blob), len(doc['meshes'])


def main():
    if len(sys.argv) != 2:
        raise SystemExit('usage: build.py <fresh raw-a or raw-b>')
    target = Path(sys.argv[1]).resolve()
    if target not in ((UNIT/'raw-a').resolve(), (UNIT/'raw-b').resolve()) or target.exists():
        raise RuntimeError('target must be fresh raw-a or raw-b inside claimed namespace')
    claim = json.loads((UNIT/'claim.json').read_text(encoding='utf-8'))
    if claim['owner'] != 'soviet-housing-conversation-video-exterior' or claim['unit'] != 'balcony-variants06':
        raise RuntimeError('invalid claim')
    for path, expected in claim['protected'].items():
        if digest(Path(path).read_bytes()) != expected:
            raise RuntimeError('protected hash changed: '+path)
    raw = Path(claim['source_model']).read_bytes()
    if digest(raw) != claim['source_sha256']:
        raise RuntimeError('source sha mismatch')
    source, binary = caps._read(raw)
    shell = copy.deepcopy(source)
    removed = {i for i,n in enumerate(shell['nodes']) if n.get('name','').startswith('balcony_') and not n['name'].endswith(('_slab','_cap'))}
    for scene in shell['scenes']:
        scene['nodes'] = [i for i in scene.get('nodes',[]) if i not in removed]
    for node in shell['nodes']:
        if 'children' in node:
            node['children'] = [i for i in node['children'] if i not in removed]
    outputs = {'shell': (glb(shell,binary), 0)}
    for style in ('open_rail','glazed_smooth','glazed_siding','glazed_aged'):
        outputs[style] = make_variant(style)
    target.mkdir()
    manifest = {'source_sha256': claim['source_sha256'], 'reference': claim['reference'], 'coordinate_contract': 'x centered, y local to floor base, z source world', 'removed_node_count': len(removed), 'files': {}}
    for name,(data,count) in outputs.items():
        (target/(name+'.glb')).write_bytes(data)
        manifest['files'][name+'.glb'] = {'sha256': digest(data), 'bytes': len(data), 'box_count': count}
    (target/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(manifest,indent=2))

if __name__ == '__main__':
    main()
