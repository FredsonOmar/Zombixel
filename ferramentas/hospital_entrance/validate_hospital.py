#!/usr/bin/env python3
"""Independent, offline GLB checks. Requires Pillow for image decoding.

Run from any directory: python ferramentas/hospital_entrance/validate_hospital.py
Optional: --glb PATH --output PATH. Exit 0=pass, 1=invalid, 2=missing input.
This is a targeted validator, not a replacement for the Khronos glTF Validator.
"""
import argparse
import base64
import hashlib
import io
import json
import math
from pathlib import Path
import struct
import sys
from urllib.parse import unquote_to_bytes

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_GLB = ROOT / 'assets/environment_3d/hospital_entrance/hospital_entrance.glb'
DEFAULT_OUTPUT = ROOT / 'output/hospital-entrance/validation.json'
COMPONENTS = {5120: ('b', 1), 5121: ('B', 1), 5122: ('h', 2), 5123: ('H', 2), 5125: ('I', 4), 5126: ('f', 4)}
TYPES = {'SCALAR': (1, 1), 'VEC2': (1, 2), 'VEC3': (1, 3), 'VEC4': (1, 4), 'MAT2': (2, 2), 'MAT3': (3, 3), 'MAT4': (4, 4)}


def validate(path):
    errors, warnings = [], []
    report = {'asset': str(path), 'status': 'failed', 'errors': errors, 'warnings': warnings,
              'scope': 'Targeted GLB structure, accessor, geometry and image checks; not full glTF conformance or engine/visual validation.'}
    def fail(msg):
        errors.append(str(msg))
    try:
        raw = path.read_bytes()
        report['bytes'] = len(raw)
        report['sha256'] = hashlib.sha256(raw).hexdigest()
        if len(raw) < 12:
            raise ValueError('Truncated GLB header')
        magic, version, length = struct.unpack_from('<4sII', raw)
        if magic != b'glTF' or version != 2 or length != len(raw):
            raise ValueError('Invalid GLB magic, version, or declared length')
        chunks, pos = [], 12
        while pos < len(raw):
            if pos + 8 > len(raw):
                raise ValueError('Truncated chunk header')
            size, kind = struct.unpack_from('<II', raw, pos)
            pos += 8
            if size % 4 or pos + size > len(raw):
                raise ValueError('Invalid chunk size or alignment')
            chunks.append((kind, raw[pos:pos + size]))
            pos += size
        if not chunks or chunks[0][0] != 0x4e4f534a or sum(k == 0x4e4f534a for k, _ in chunks) != 1:
            raise ValueError('GLB must start with exactly one JSON chunk')
        bins = [v for k, v in chunks if k == 0x004e4942]
        if len(bins) > 1 or (bins and chunks[1][0] != 0x004e4942):
            raise ValueError('Invalid BIN chunk ordering/count')
        if any(k not in (0x4e4f534a, 0x004e4942) for k, _ in chunks):
            warnings.append('Unknown GLB chunks present')
        doc = json.loads(chunks[0][1].decode('utf-8'))
        if doc.get('asset', {}).get('version') != '2.0':
            fail('asset.version must be 2.0')
        report['chunks'] = [{'type': f'{k:08x}', 'bytes': len(v)} for k, v in chunks]
        buffers = []
        for i, b in enumerate(doc.get('buffers', [])):
            uri = b.get('uri')
            if uri is None:
                if i != 0 or not bins:
                    raise ValueError(f'buffer {i}: missing BIN chunk')
                data = bins[0]
                if len(data) - b['byteLength'] not in range(4):
                    raise ValueError(f'buffer {i}: invalid BIN padding or length')
            elif uri.startswith('data:'):
                header, payload = uri.split(',', 1)
                data = base64.b64decode(payload, validate=True) if header.endswith(';base64') else unquote_to_bytes(payload)
            else:
                raise ValueError(f'buffer {i}: external URI unsupported in independent GLB validation')
            if len(data) < b['byteLength']:
                raise ValueError(f'buffer {i}: truncated')
            buffers.append(data[:b['byteLength']])
        views = doc.get('bufferViews', [])
        for i, view in enumerate(views):
            bi = view['buffer']; start = view.get('byteOffset', 0); size = view['byteLength']
            if not isinstance(bi, int) or bi < 0 or bi >= len(buffers) or start < 0 or size <= 0 or start + size > len(buffers[bi]):
                raise ValueError(f'bufferView {i}: invalid range')
        def read_elements(view_index, offset, count, component, typ, stride_allowed=True):
            if not isinstance(view_index, int) or not 0 <= view_index < len(views):
                raise ValueError('invalid bufferView index')
            v = views[view_index]; fmt, size = COMPONENTS[component]; cols, rows = TYPES[typ]
            column_size = rows * size
            column_stride = (column_size + 3) // 4 * 4 if cols > 1 else column_size
            element_size = cols * column_stride
            stride = v.get('byteStride', element_size) if stride_allowed else element_size
            if not stride_allowed and 'byteStride' in v:
                raise ValueError('sparse bufferView must not have byteStride')
            if stride < element_size or stride % size or ('byteStride' in v and (stride < 4 or stride > 252 or stride % 4)):
                raise ValueError('invalid byteStride')
            if offset < 0 or offset % size or (v.get('byteOffset', 0) + offset) % size or count < 1 or offset + (count - 1) * stride + element_size > v['byteLength']:
                raise ValueError('accessor exceeds bufferView or is misaligned')
            data = buffers[v['buffer']]; base = v.get('byteOffset', 0) + offset
            result = []
            for n in range(count):
                vals = []
                for col in range(cols):
                    vals.extend(struct.unpack_from('<' + fmt * rows, data, base + n * stride + col * column_stride))
                result.append(tuple(vals))
            return result
        accessors = doc.get('accessors', []); decoded = []
        for i, a in enumerate(accessors):
            try:
                ct = a['componentType']; typ = a['type']; count = a['count']
                if ct not in COMPONENTS or typ not in TYPES or not isinstance(count, int) or count < 1:
                    raise ValueError('invalid componentType, type or count')
                width = TYPES[typ][0] * TYPES[typ][1]
                if 'bufferView' in a:
                    vals = read_elements(a['bufferView'], a.get('byteOffset', 0), count, ct, typ)
                else:
                    if a.get('byteOffset', 0):
                        raise ValueError('byteOffset without bufferView')
                    vals = [(0,) * width for _ in range(count)]
                if 'sparse' in a:
                    s = a['sparse']; n = s['count']; ind = s['indices']; sv = s['values']
                    if not isinstance(n, int) or not 1 <= n <= count or ind['componentType'] not in (5121, 5123, 5125):
                        raise ValueError('invalid sparse count or index type')
                    indexes = [x[0] for x in read_elements(ind['bufferView'], ind.get('byteOffset', 0), n, ind['componentType'], 'SCALAR', False)]
                    if any(x >= count for x in indexes) or any(x >= y for x, y in zip(indexes, indexes[1:])):
                        raise ValueError('invalid sparse indices')
                    replacements = read_elements(sv['bufferView'], sv.get('byteOffset', 0), n, ct, typ, False)
                    for idx, value in zip(indexes, replacements): vals[idx] = value
                if any(not math.isfinite(x) for row in vals for x in row):
                    raise ValueError('non-finite accessor value')
                decoded.append(vals)
            except (KeyError, TypeError, ValueError, IndexError, struct.error) as exc:
                fail(f'accessor {i}: {exc}'); decoded.append(None)
        counts = {'meshes': len(doc.get('meshes', [])), 'nodes': len(doc.get('nodes', [])), 'materials': len(doc.get('materials', [])), 'accessors': len(accessors), 'images': len(doc.get('images', [])), 'textures': len(doc.get('textures', [])), 'primitives': 0, 'vertices': 0, 'triangles': 0}
        def accessor(idx):
            if not isinstance(idx, int) or idx < 0 or idx >= len(accessors) or decoded[idx] is None:
                raise ValueError(f'invalid accessor reference {idx}')
            return accessors[idx], decoded[idx]
        for mi, mesh in enumerate(doc.get('meshes', [])):
            for pi, prim in enumerate(mesh.get('primitives', [])):
                counts['primitives'] += 1
                try:
                    attrs = prim['attributes']; pa, positions = accessor(attrs['POSITION'])
                    if pa['type'] != 'VEC3' or pa['componentType'] != 5126:
                        raise ValueError('POSITION must be float VEC3')
                    n = len(positions); counts['vertices'] += n
                    for name, idx in attrs.items():
                        a, values = accessor(idx)
                        if len(values) != n: fail(f'mesh {mi} primitive {pi}: {name} count mismatch')
                        if name in ('NORMAL', 'TANGENT'):
                            expected = 'VEC3' if name == 'NORMAL' else 'VEC4'
                            if a['type'] != expected or a['componentType'] != 5126:
                                fail(f'mesh {mi} primitive {pi}: {name} must be float {expected}'); continue
                            for j, value in enumerate(values):
                                norm = math.sqrt(sum(x*x for x in value[:3]))
                                if abs(norm - 1) > 0.02 or (name == 'TANGENT' and abs(abs(value[3]) - 1) > 1e-5):
                                    fail(f'mesh {mi} primitive {pi}: invalid {name} at {j}'); break
                    mode = prim.get('mode', 4)
                    if mode not in range(7): raise ValueError('invalid primitive mode')
                    if 'indices' in prim:
                        ia, indices = accessor(prim['indices'])
                        if ia['type'] != 'SCALAR' or ia['componentType'] not in (5121, 5123, 5125) or ia.get('normalized', False):
                            raise ValueError('indices must be unsigned scalar integers')
                        if any(v[0] >= n for v in indices): raise ValueError('index out of range')
                        num = len(indices)
                    else: num = n
                    if mode == 4:
                        if num % 3: fail(f'mesh {mi} primitive {pi}: triangle index count not divisible by 3')
                        counts['triangles'] += num // 3
                    elif mode in (5, 6): counts['triangles'] += max(0, num - 2)
                except (KeyError, TypeError, ValueError) as exc:
                    fail(f'mesh {mi} primitive {pi}: {exc}')
        report['counts'] = counts
        report['images'] = []
        for i, image in enumerate(doc.get('images', [])):
            try:
                if 'bufferView' in image:
                    vi = image['bufferView']
                    if not isinstance(vi, int) or not 0 <= vi < len(views): raise ValueError('invalid bufferView')
                    v = views[vi]; start = v.get('byteOffset', 0); data = buffers[v['buffer']][start:start + v['byteLength']]
                else:
                    uri = image['uri']
                    if not uri.startswith('data:'): raise ValueError('external image URI unsupported')
                    header, payload = uri.split(',', 1)
                    data = base64.b64decode(payload, validate=True) if header.endswith(';base64') else unquote_to_bytes(payload)
                from PIL import Image
                with Image.open(io.BytesIO(data)) as im:
                    im.load(); info = {'index': i, 'format': im.format, 'width': im.width, 'height': im.height, 'sha256': hashlib.sha256(data).hexdigest()}
                mime = image.get('mimeType')
                if mime in ('image/png', 'image/jpeg') and info['format'] != {'image/png': 'PNG', 'image/jpeg': 'JPEG'}[mime]:
                    raise ValueError('image MIME type disagrees with decoded format')
                report['images'].append(info)
            except Exception as exc:
                fail(f'image {i}: decode failed: {exc}')
        for i, texture in enumerate(doc.get('textures', [])):
            if 'source' in texture and (not isinstance(texture['source'], int) or not 0 <= texture['source'] < counts['images']):
                fail(f'texture {i}: invalid image source')
        if doc.get('extensionsRequired'):
            warnings.append('Required extensions not validated: ' + ', '.join(doc['extensionsRequired']))
    except (OSError, ValueError, KeyError, IndexError, TypeError, struct.error, UnicodeError) as exc:
        fail(f'GLB: {exc}')
    if not errors:
        report['status'] = 'passed_with_warnings' if warnings else 'passed'
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--glb', type=Path, default=DEFAULT_GLB)
    parser.add_argument('--output', type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    if not args.glb.is_file():
        print(f'GLB not found: {args.glb}', file=sys.stderr)
        return 2
    report = validate(args.glb)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f"{report['status']}: {args.output}")
    return 0 if not report['errors'] else 1


if __name__ == '__main__':
    sys.exit(main())
