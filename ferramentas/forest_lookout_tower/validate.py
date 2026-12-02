"""Strict offline GLB resource audit; prints JSON, never modifies the asset.

Contract: python ferramentas/forest_lookout_tower/validate.py candidate.glb [--source PATH ...]
Requires numpy and Pillow. Rejects sparse/external buffers and external images.
This is not a full glTF conformance, geometry, engine, or visual audit.
"""
import base64
import argparse
import hashlib
import importlib.util
import io
import json
import math
from pathlib import Path
import struct
import sys

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]

spec = importlib.util.spec_from_file_location('pipe_tangent_check', ROOT / 'ferramentas/structure_completion_batch/tangent_check.py')
tangent_check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tangent_check)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def ref(seq, index, label):
    require(type(index) is int and 0 <= index < len(seq), 'invalid ' + label + ' index')
    return seq[index]


def integer(value, label, minimum=0):
    require(type(value) is int and value >= minimum, 'invalid ' + label)
    return value


class Audit:
    def __init__(self, raw):
        require(len(raw) >= 20, 'short GLB')
        magic, version, total = struct.unpack_from('<4sII', raw)
        require(magic == b'glTF' and version == 2 and total == len(raw), 'invalid GLB header')
        chunks = []
        offset = 12
        while offset < len(raw):
            require(offset + 8 <= len(raw), 'truncated chunk header')
            size, kind = struct.unpack_from('<I4s', raw, offset); offset += 8
            require(size % 4 == 0 and offset + size <= len(raw), 'invalid chunk length')
            chunks.append((kind, raw[offset:offset+size])); offset += size
        require(len(chunks) == 2 and chunks[0][0] == b'JSON' and chunks[1][0] == b'BIN\0', 'expected one JSON then one BIN chunk')
        self.doc = json.loads(chunks[0][1].decode('utf8'), parse_constant=lambda x: (_ for _ in ()).throw(ValueError('nonfinite JSON')))
        self.blob = chunks[1][1]
        require(self.doc.get('asset', {}).get('version') == '2.0', 'not glTF 2.0')
        buffers = self.doc.get('buffers', [])
        require(len(buffers) == 1 and 'uri' not in buffers[0], 'requires one embedded buffer')
        n = integer(buffers[0].get('byteLength'), 'buffer length', 1)
        require(n <= len(self.blob) <= n + 3 and all(x == 0 for x in self.blob[n:]), 'invalid BIN length or padding')
        self.blob = self.blob[:n]
        for i in range(len(self.doc.get('bufferViews', []))):
            self.view(i)

    def view(self, i):
        v = ref(self.doc.get('bufferViews', []), i, 'bufferView')
        require(v.get('buffer') == 0, 'external bufferView')
        start = integer(v.get('byteOffset', 0), 'view offset')
        length = integer(v.get('byteLength'), 'view length', 1)
        require(start + length <= len(self.blob), 'bufferView exceeds buffer')
        return v, self.blob[start:start+length]

    def accessor(self, i):
        a = ref(self.doc.get('accessors', []), i, 'accessor')
        require('sparse' not in a and 'bufferView' in a, 'sparse or missing bufferView unsupported')
        v, data = self.view(a['bufferView'])
        types = {5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}
        widths = {'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
        require(a.get('componentType') in types and a.get('type') in widths, 'unsupported accessor format')
        dt = np.dtype(types[a['componentType']]); width = widths[a['type']]
        count = integer(a.get('count'), 'accessor count', 1)
        off = integer(a.get('byteOffset', 0), 'accessor offset')
        stride = integer(v.get('byteStride', width * dt.itemsize), 'stride', 1)
        require(off % dt.itemsize == 0 and (v.get('byteOffset', 0)+off) % dt.itemsize == 0, 'unaligned accessor')
        require(stride >= width*dt.itemsize and stride % dt.itemsize == 0 and (('byteStride' not in v) or (4 <= stride <= 252 and stride % 4 == 0)), 'invalid stride')
        require(off + (count-1)*stride + width*dt.itemsize <= len(data), 'accessor exceeds bufferView')
        arr = np.ndarray((count, width), dtype=dt, buffer=data, offset=off, strides=(stride,dt.itemsize)).copy()
        require(np.isfinite(arr).all(), 'nonfinite accessor')
        if a.get('normalized', False):
            require(dt.kind in 'iu' and a['componentType'] != 5125, 'invalid normalized accessor')
            arr = arr.astype(float) / np.iinfo(dt).max
            if dt.kind == 'i': arr = np.maximum(arr, -1)
        return a, arr


def check(path, sources=()):
    raw = Path(path).read_bytes(); audit = Audit(raw); d = audit.doc
    require(not d.get('extensionsRequired'), 'required extensions unsupported')
    for i in range(len(d.get('accessors', []))): audit.accessor(i)
    images = []
    for im in d.get('images', []):
        if 'bufferView' in im:
            require('uri' not in im and im.get('mimeType') in ('image/png','image/jpeg'), 'invalid embedded image')
            v, payload = audit.view(im['bufferView']); require('byteStride' not in v, 'strided image')
            mime = im['mimeType']
        else:
            uri = im.get('uri', '')
            require(uri.startswith(('data:image/png;base64,','data:image/jpeg;base64,')), 'image must be embedded PNG/JPEG')
            header, encoded = uri.split(',', 1); mime = header[5:].split(';')[0]
            payload = base64.b64decode(encoded, validate=True)
        with Image.open(io.BytesIO(payload)) as image:
            require(image.format == {'image/png':'PNG','image/jpeg':'JPEG'}[mime], 'image MIME mismatch')
            image.load()
            require(image.width > 0 and image.height > 0, 'empty image')
            images.append({'format':image.format,'size':[image.width,image.height],'sha256':hashlib.sha256(payload).hexdigest()})
    for tex in d.get('textures', []):
        ref(d.get('images', []), tex.get('source'), 'texture source')
        if 'sampler' in tex: ref(d.get('samplers', []), tex['sampler'], 'sampler')
    def scan_material(value):
        if isinstance(value, dict):
            for key, child in value.items():
                if key.endswith('Texture') and isinstance(child, dict) and 'index' in child:
                    ref(d.get('textures', []), child['index'], 'material texture')
                    require(child.get('texCoord', 0) == 0, 'only TEXCOORD_0 texture slots supported')
                scan_material(child)
        elif isinstance(value, list):
            for child in value: scan_material(child)
        elif isinstance(value, float): require(math.isfinite(value), 'nonfinite material')
    for material in d.get('materials', []): scan_material(material)
    meshes = d.get('meshes', []); require(meshes, 'no meshes')
    primitive_count = 0
    tangents = {'triangles':0, 'checked_corners':0, 'bad_corners':0, 'uv_degenerate_triangles':0,
                'min_tangent_alignment':None, 'min_signed_bitangent_alignment':None,
                'analytic_primitives_without_basis':0}
    for mesh in meshes:
        primitives = mesh.get('primitives', []); require(primitives, 'empty mesh')
        for prim in primitives:
            primitive_count += 1
            require(prim.get('mode',4) == 4, 'only triangles supported')
            attrs = prim.get('attributes', {})
            arrays = {}
            material = ref(d.get('materials', []), prim['material'], 'material') if 'material' in prim else {}
            def has_texture(obj):
                if isinstance(obj, dict):
                    return any((k.endswith('Texture') and isinstance(v, dict) and 'index' in v) or has_texture(v) for k,v in obj.items())
                return isinstance(obj, list) and any(has_texture(v) for v in obj)
            textured = has_texture(material)
            has_basis = 'TANGENT' in attrs and 'TEXCOORD_0' in attrs
            require(not textured or has_basis, 'textured primitive requires tangent and TEXCOORD_0')
            fields = [('POSITION','VEC3'),('NORMAL','VEC3')]
            if 'TANGENT' in attrs: fields.append(('TANGENT','VEC4'))
            if 'TEXCOORD_0' in attrs: fields.append(('TEXCOORD_0','VEC2'))
            for name, shape in fields:
                a, arr = audit.accessor(attrs.get(name)); require(a['type'] == shape, 'invalid '+name+' type')
                require(a['componentType'] == 5126 and not a.get('normalized',False), name+' must be float')
                arrays[name] = arr
            p,n = arrays['POSITION'], arrays['NORMAL']
            require(len(p) and len(p)==len(n) and all(len(x)==len(p) for x in arrays.values()), 'attribute count mismatch')
            for name, idx in attrs.items():
                _, extra = audit.accessor(idx); require(len(extra)==len(p), 'attribute count mismatch: '+name)
            if 'indices' in prim:
                a, idx = audit.accessor(prim['indices'])
                require(a['type']=='SCALAR' and a['componentType'] in (5121,5123,5125) and not a.get('normalized',False), 'invalid index accessor format')
                idx = idx[:,0].astype(np.int64)
            else: idx = np.arange(len(p))
            require(len(idx)>0 and len(idx)%3==0 and np.all(idx<len(p)), 'invalid triangle indices')
            ix = idx.reshape(-1,3)
            require(np.all(np.linalg.norm(np.cross(p[ix[:,1]]-p[ix[:,0]],p[ix[:,2]]-p[ix[:,0]]),axis=1)>1e-10), 'degenerate triangle')
            require(np.all(np.abs(np.linalg.norm(n,axis=1)-1)<0.02), 'nonunit normals')
            if 'TANGENT' in arrays:
                t = arrays['TANGENT']
                require(np.all(np.abs(np.linalg.norm(t[:,:3],axis=1)-1)<0.02), 'nonunit tangents')
                require(np.all(np.abs(np.sum(n*t[:,:3],axis=1))<0.05), 'nonorthogonal tangents')
                require(np.all(np.abs(np.abs(t[:,3])-1)<0.001), 'invalid tangent W')
            if has_basis:
                uv = arrays['TEXCOORD_0']
                for ids in ix:
                    r=tangent_check.triangle_basis(p[ids],uv[ids],n[ids],t[ids])
                    tangents['triangles'] += 1
                    tangents['checked_corners'] += int(r['checked_corners'])
                    tangents['bad_corners'] += int(r['bad_corners'])
                    tangents['uv_degenerate_triangles'] += int(r['uv_degenerate'])
                    for key in ('min_tangent_alignment','min_signed_bitangent_alignment'):
                        if r[key] is not None:
                            val=float(r[key]); old=tangents[key]
                            tangents[key]=val if old is None else min(old,val)
            else:
                tangents['analytic_primitives_without_basis'] += 1
    tangents['passed'] = not (tangents['bad_corners'] or tangents['uv_degenerate_triangles'])
    require(tangents['passed'], 'tangent UV derivative audit failed: '+str(tangents))
    nodes = d.get('nodes', []); scenes = d.get('scenes', [])
    scene = ref(scenes, d.get('scene',0), 'scene'); visited = set()
    def walk(i, stack):
        node = ref(nodes, i, 'node'); require(i not in stack and i not in visited, 'cycle or repeated scene node'); visited.add(i)
        for k, length in [('translation',3),('rotation',4),('scale',3),('matrix',16)]:
            if k in node:
                require(isinstance(node[k],list) and len(node[k])==length and all(type(x) in (int,float) and math.isfinite(x) for x in node[k]), 'invalid node '+k)
        require(not ('matrix' in node and any(k in node for k in ('translation','rotation','scale'))), 'mixed node matrix and TRS')
        if 'mesh' in node: ref(meshes,node['mesh'],'node mesh')
        for child in node.get('children',[]): walk(child,stack | {i})
    for i in scene.get('nodes', []): walk(i,set())
    require(any('mesh' in nodes[i] for i in visited), 'scene has no mesh instances')
    provenance = [{'path':str(Path(s)), 'sha256':hashlib.sha256(Path(s).read_bytes()).hexdigest()} for s in sources]
    return {'status':'pass','target':str(Path(path)),'sha256':hashlib.sha256(raw).hexdigest(),'source_hashes':provenance,'meshes':len(meshes),'primitives':primitive_count,'images':images,'tangent_audit':tangents,'limitations':['Source hashes record supplied files; they do not prove derivation or embedded image identity.','Strict resource subset, not full glTF conformance.','Analytic primitives lacking a complete basis are excluded from derivative checks.','No structure, support, engine import, render or aesthetic evaluation.']}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', type=Path)
    parser.add_argument('--source', action='append', default=[], type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(check(args.target, args.source), indent=2, allow_nan=False))
    except Exception as exc:
        print('VALIDATION FAILED: '+repr(exc), file=sys.stderr)
        raise SystemExit(1)
