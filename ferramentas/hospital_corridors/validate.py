#!/usr/bin/env python3
"""Audit the four hospital corridor GLBs. No work is performed on import.

Run: python ferramentas/hospital_corridors/validate.py
Exit codes: 0 all pass, 1 invalid asset, 2 missing/unreadable asset.
"""
from __future__ import annotations

import base64
import io
import json
import math
import struct
import sys
from pathlib import Path
from urllib.parse import unquote_to_bytes

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / 'assets/environment_3d/hospital_corridors'
REPORT = ROOT / 'output/hospital-corridors/validation.json'
NAMES = ('straight', 'corner', 't', 'cross')
COMPONENTS = {5120: ('b', 1), 5121: ('B', 1), 5122: ('h', 2), 5123: ('H', 2), 5125: ('I', 4), 5126: ('f', 4)}
WIDTHS = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT2': 4, 'MAT3': 9, 'MAT4': 16}


class Invalid(Exception):
    pass


def require(condition, message):
    if not condition:
        raise Invalid(message)


def index(seq, i, label):
    require(isinstance(i, int) and not isinstance(i, bool) and 0 <= i < len(seq), f'{label}: invalid index {i!r}')
    return seq[i]


def integer(v, label, minimum=0):
    require(isinstance(v, int) and not isinstance(v, bool) and v >= minimum, f'{label}: invalid integer {v!r}')
    return v


def load_glb(path):
    raw = path.read_bytes()
    require(len(raw) >= 12, 'GLB header truncated')
    magic, version, total = struct.unpack_from('<4sII', raw)
    require(magic == b'glTF' and version == 2, 'not a glTF 2.0 GLB')
    require(total == len(raw), f'GLB declared length {total} differs from actual {len(raw)}')
    chunks, offset = [], 12
    while offset < len(raw):
        require(offset + 8 <= len(raw), 'truncated chunk header')
        size, kind = struct.unpack_from('<I4s', raw, offset)
        offset += 8
        require(size % 4 == 0 and offset + size <= len(raw), 'invalid or truncated chunk')
        chunks.append((kind, raw[offset:offset + size]))
        offset += size
    require(chunks and chunks[0][0] == b'JSON', 'first chunk must be JSON')
    require(sum(k == b'JSON' for k, _ in chunks) == 1, 'expected exactly one JSON chunk')
    require(sum(k == b'BIN\x00' for k, _ in chunks) <= 1, 'multiple BIN chunks')
    require(not any(k == b'BIN\x00' for k, _ in chunks[2:]), 'BIN chunk must immediately follow JSON')
    doc = json.loads(chunks[0][1].decode('utf-8'))
    require(isinstance(doc, dict) and doc.get('asset', {}).get('version') == '2.0', 'asset.version must be 2.0')
    binary = next((v for k, v in chunks if k == b'BIN\x00'), b'')
    return doc, binary, [k.decode('ascii', 'replace') for k, _ in chunks]


def uri_bytes(uri, directory):
    require(isinstance(uri, str), 'URI must be a string')
    if uri.startswith('data:'):
        header, sep, data = uri.partition(',')
        require(bool(sep), 'invalid data URI')
        return base64.b64decode(data, validate=True) if header.endswith(';base64') else unquote_to_bytes(data)
    require('://' not in uri and not uri.startswith(('/', '\\')), 'external network/absolute URI not supported')
    relative = unquote_to_bytes(uri).decode('utf-8')
    target = (directory / relative).resolve()
    require(target.is_relative_to(directory.resolve()), 'URI escapes asset directory')
    return target.read_bytes()


class Audit:
    def __init__(self, path):
        self.path = path
        self.errors = []
        self.warnings = []
        self.metrics = {'accessors': 0, 'meshes': 0, 'primitives': 0, 'triangles': 0, 'degenerate_triangles': 0, 'images': []}
        self.doc, self.bin, chunks = load_glb(path)
        self.metrics['chunks'] = chunks
        self.buffers = []
        for i, b in enumerate(self.doc.get('buffers', [])):
            length = integer(b.get('byteLength'), f'buffer {i} byteLength')
            if 'uri' in b:
                data = uri_bytes(b['uri'], path.parent)
                require(len(data) >= length, f'buffer {i} is truncated')
            else:
                require(i == 0 and self.bin, 'missing GLB BIN buffer')
                data = self.bin
                require(length <= len(data) <= length + 3, 'BIN length disagrees with buffer byteLength')
            self.buffers.append(data[:length])
        require(not self.bin or self.doc.get('buffers'), 'BIN chunk has no buffer')
        self.views = self.doc.get('bufferViews', [])
        for i, view in enumerate(self.views):
            buf = index(self.buffers, view.get('buffer'), f'bufferView {i} buffer')
            start = integer(view.get('byteOffset', 0), f'bufferView {i} offset')
            size = integer(view.get('byteLength'), f'bufferView {i} length', 1)
            require(start + size <= len(buf), f'bufferView {i} exceeds buffer')
            if 'byteStride' in view:
                stride = integer(view['byteStride'], f'bufferView {i} stride', 4)
                require(stride <= 252 and stride % 4 == 0, f'bufferView {i}: invalid stride')
        self.accessors = self.doc.get('accessors', [])
        self.cache = {}

    def view_data(self, vi):
        view = index(self.views, vi, 'bufferView')
        buf = index(self.buffers, view['buffer'], 'bufferView buffer')
        start = view.get('byteOffset', 0)
        return view, buf[start:start + view['byteLength']]

    def read_elements(self, view_index, offset, count, ctype, typ, label, use_stride=True):
        view, data = self.view_data(view_index)
        fmt, size = COMPONENTS[ctype]
        n = WIDTHS[typ]
        # glTF matrix columns of 1- or 2-byte elements have 4-byte alignment.
        if typ.startswith('MAT'):
            dim = int(typ[-1]); col = ((dim * size + 3) // 4) * 4
            positions = [c * col + r * size for c in range(dim) for r in range(dim)]
            element_size = dim * col
        else:
            positions = [j * size for j in range(n)]
            element_size = n * size
        stride = view.get('byteStride', element_size) if use_stride else element_size
        require(stride >= element_size and stride % size == 0, f'{label}: invalid stride')
        require(offset % size == 0 and (view.get('byteOffset', 0) + offset) % size == 0, f'{label}: misaligned offset')
        require(offset + (count - 1) * stride + element_size <= len(data), f'{label}: exceeds bufferView')
        return [tuple(struct.unpack_from('<' + fmt, data, offset + i * stride + p)[0] for p in positions) for i in range(count)]

    def accessor(self, ai):
        if ai in self.cache:
            return self.cache[ai]
        a = index(self.accessors, ai, 'accessor')
        label = f'accessor {ai}'
        ct, typ = a.get('componentType'), a.get('type')
        require(ct in COMPONENTS and typ in WIDTHS, f'{label}: invalid component/type')
        count = integer(a.get('count'), f'{label} count', 1)
        offset = integer(a.get('byteOffset', 0), f'{label} offset')
        if 'bufferView' in a:
            values = self.read_elements(a['bufferView'], offset, count, ct, typ, label)
        else:
            require(offset == 0, f'{label}: byteOffset without bufferView')
            values = [(0,) * WIDTHS[typ] for _ in range(count)]
        if 'sparse' in a:
            sp = a['sparse']; sc = integer(sp.get('count'), f'{label} sparse count', 1)
            require(sc <= count, f'{label}: sparse count exceeds count')
            ids = sp['indices']; vals = sp['values']; ict = ids.get('componentType')
            require(ict in (5121, 5123, 5125), f'{label}: invalid sparse index type')
            ind = self.read_elements(ids['bufferView'], integer(ids.get('byteOffset', 0), 'sparse index offset'), sc, ict, 'SCALAR', label + ' sparse indices', False)
            rep = self.read_elements(vals['bufferView'], integer(vals.get('byteOffset', 0), 'sparse value offset'), sc, ct, typ, label + ' sparse values', False)
            previous = -1
            for (j,), value in zip(ind, rep):
                require(previous < j < count, f'{label}: sparse indices not strictly increasing/in range')
                values[j] = value; previous = j
        require(all(math.isfinite(x) for row in values for x in row), f'{label}: non-finite values')
        for bound in ('min', 'max'):
            if bound in a:
                b = a[bound]
                require(isinstance(b, list) and len(b) == WIDTHS[typ] and all(isinstance(x, (float, int)) and math.isfinite(x) for x in b), f'{label}: invalid {bound}')
                actual = [getattr(__builtins__, bound)(r[j] for r in values) if not isinstance(__builtins__, dict) else __builtins__[bound](r[j] for r in values) for j in range(WIDTHS[typ])]
                require(all(math.isclose(x, y, rel_tol=1e-5, abs_tol=1e-6) for x, y in zip(actual, b)), f'{label}: {bound} does not match data')
        self.cache[ai] = values
        return values

    def audit_image(self, image, i):
        require(('uri' in image) != ('bufferView' in image), f'image {i}: expected exactly one of uri/bufferView')
        if 'uri' in image:
            data = uri_bytes(image['uri'], self.path.parent)
        else:
            _, data = self.view_data(image['bufferView'])
            require(image.get('mimeType') in ('image/png', 'image/jpeg', 'image/ktx2'), f'image {i}: missing or unsupported MIME type')
        try:
            from PIL import Image
        except ImportError:
            self.warnings.append(f'image {i}: Pillow unavailable; image decoding not verified')
            self.metrics['images'].append({'index': i, 'bytes': len(data), 'decoded': False})
            return
        try:
            with Image.open(io.BytesIO(data)) as im:
                im.load()
                fmt, dimensions = im.format, list(im.size)
        except Exception as exc:
            raise Invalid(f'image {i}: cannot decode: {exc}') from exc
        mime = image.get('mimeType')
        expected = {'PNG': 'image/png', 'JPEG': 'image/jpeg', 'KTX2': 'image/ktx2'}.get(fmt)
        require(not mime or expected == mime, f'image {i}: MIME {mime} does not match {fmt}')
        self.metrics['images'].append({'index': i, 'bytes': len(data), 'format': fmt, 'size': dimensions, 'decoded': True})

    def primitive(self, p, label):
        attrs = p.get('attributes', {})
        require(isinstance(attrs, dict) and 'POSITION' in attrs, f'{label}: missing POSITION')
        pa = index(self.accessors, attrs['POSITION'], label + ' POSITION')
        require(pa.get('type') == 'VEC3' and pa.get('componentType') == 5126, f'{label}: POSITION must be float VEC3')
        positions = self.accessor(attrs['POSITION']); n = len(positions)
        if 'min' not in pa or 'max' not in pa:
            self.errors.append(f'{label}: POSITION missing min/max')
        for name, ai in attrs.items():
            a = index(self.accessors, ai, label + ' ' + name); values = self.accessor(ai)
            require(len(values) == n, f'{label}: {name} count differs from POSITION')
            typ, ct = a.get('type'), a.get('componentType')
            if name == 'NORMAL':
                require(typ == 'VEC3' and ct == 5126, f'{label}: NORMAL must be float VEC3')
                bad = sum(not math.isclose(math.sqrt(sum(x*x for x in v)), 1, abs_tol=0.02) for v in values)
                if bad: self.errors.append(f'{label}: {bad} non-unit NORMAL vectors')
            elif name == 'TANGENT':
                require(typ == 'VEC4' and ct == 5126, f'{label}: TANGENT must be float VEC4')
                bad = sum(not math.isclose(math.sqrt(sum(x*x for x in v[:3])), 1, abs_tol=0.02) or not math.isclose(abs(v[3]), 1, abs_tol=1e-5) for v in values)
                if bad: self.errors.append(f'{label}: {bad} invalid TANGENT vectors')
                if 'NORMAL' in attrs:
                    normals = self.accessor(attrs['NORMAL'])
                    bad = sum(abs(sum(x*y for x,y in zip(t[:3], normal))) > 0.02 for t,normal in zip(values,normals))
                    if bad: self.errors.append(f'{label}: {bad} tangents not orthogonal to normals')
            elif name.startswith('TEXCOORD_'):
                require(typ == 'VEC2' and (ct == 5126 or (ct in (5121, 5123) and a.get('normalized') is True)), f'{label}: invalid {name} format')
        for name in ('NORMAL', 'TANGENT', 'TEXCOORD_0'):
            if name not in attrs: self.warnings.append(f'{label}: {name} absent; rendering consequences depend on materials/import')
        if 'indices' in p:
            a = index(self.accessors, p['indices'], label + ' indices')
            require(a.get('type') == 'SCALAR' and a.get('componentType') in (5121, 5123, 5125) and not a.get('normalized', False), f'{label}: invalid index accessor')
            ids = [v[0] for v in self.accessor(p['indices'])]
            require(all(i < n for i in ids), f'{label}: index out of vertex range')
        else:
            ids = list(range(n))
        mode = p.get('mode', 4)
        require(mode in range(7), f'{label}: invalid primitive mode')
        if mode not in (4, 5, 6):
            self.warnings.append(f'{label}: non-triangle mode {mode}'); return
        if mode == 4:
            require(len(ids) % 3 == 0, f'{label}: triangle index count not divisible by three')
            triangles = (ids[i:i+3] for i in range(0, len(ids), 3))
        elif mode == 5:
            triangles = (ids[i:i+3] for i in range(len(ids)-2))
        else:
            triangles = ([ids[0], ids[i], ids[i+1]] for i in range(1, len(ids)-1)) if ids else iter(())
        require(len(ids) >= 3, f'{label}: fewer than three triangle vertices')
        for x, y, z in triangles:
            a,b,c = positions[x], positions[y], positions[z]
            u = [b[i]-a[i] for i in range(3)]; v = [c[i]-a[i] for i in range(3)]
            cross = (u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0])
            self.metrics['triangles'] += 1
            if x == y or y == z or z == x or sum(q*q for q in cross) <= 1e-24:
                self.metrics['degenerate_triangles'] += 1

    def run(self):
        for i in range(len(self.accessors)):
            try: self.accessor(i)
            except Exception as e: self.errors.append(f'accessor {i}: {type(e).__name__}: {e}')
        self.metrics['accessors'] = len(self.accessors)
        for i, image in enumerate(self.doc.get('images', [])):
            try: self.audit_image(image, i)
            except Exception as e: self.errors.append(f'image {i}: {type(e).__name__}: {e}')
        meshes = self.doc.get('meshes', []); self.metrics['meshes'] = len(meshes)
        if not meshes: self.errors.append('no meshes')
        for mi, mesh in enumerate(meshes):
            primitives = mesh.get('primitives', [])
            if not primitives: self.errors.append(f'mesh {mi}: no primitives')
            for pi, primitive in enumerate(primitives):
                self.metrics['primitives'] += 1
                try: self.primitive(primitive, f'mesh {mi} primitive {pi}')
                except Exception as e: self.errors.append(f'mesh {mi} primitive {pi}: {type(e).__name__}: {e}')
        if self.metrics['degenerate_triangles']:
            self.warnings.append(f"{self.metrics['degenerate_triangles']} degenerate triangles (strip stitching can be intentional)")
        if self.doc.get('extensionsRequired'):
            self.warnings.append('Required extensions are not fully validated: ' + ', '.join(self.doc['extensionsRequired']))
        self.warnings.append('Connector alignment, metadata, material appearance, UV overlap, engine import and scene transforms were not verified.')
        return {'file': str(self.path.relative_to(ROOT)).replace('\\', '/'), 'status': 'invalid' if self.errors else ('warning' if self.warnings else 'pass'), 'errors': self.errors, 'warnings': self.warnings, 'metrics': self.metrics}


def main():
    results = []
    for name in NAMES:
        path = ASSETS / f'corridor_{name}.glb'
        rel = str(path.relative_to(ROOT)).replace('\\', '/')
        if not path.is_file():
            results.append({'file': rel, 'status': 'missing', 'errors': ['file not found'], 'warnings': [], 'metrics': {}})
            continue
        try:
            results.append(Audit(path).run())
        except Exception as exc:
            results.append({'file': rel, 'status': 'invalid', 'errors': [f'{type(exc).__name__}: {exc}'], 'warnings': [], 'metrics': {}})
    status = 'invalid' if any(x['status'] == 'invalid' for x in results) else 'missing' if any(x['status'] == 'missing' for x in results) else 'warning' if any(x['status'] == 'warning' for x in results) else 'pass'
    report = {'schema_version': 1, 'status': status, 'assets': results}
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 1 if status == 'invalid' else 2 if status == 'missing' else 0


if __name__ == '__main__':
    sys.exit(main())
