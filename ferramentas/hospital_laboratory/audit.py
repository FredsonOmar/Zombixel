#!/usr/bin/env python3
"""Audit a GLB without importing it into an engine. Requires Pillow for images."""
import argparse
import base64
import hashlib
import io
import json
import math
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_GLB = ROOT / 'assets/environment_3d/hospital_laboratory/laboratorio_hospitalar.glb'
DEFAULT_REPORT = ROOT / 'output/hospital-laboratory/audit.json'
COMP = {5120: ('b', 1), 5121: ('B', 1), 5122: ('h', 2), 5123: ('H', 2), 5125: ('I', 4), 5126: ('f', 4)}
WIDTH = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT2': 4, 'MAT3': 9, 'MAT4': 16}

class Audit:
    def __init__(self, path):
        self.path = path
        self.doc = {}
        self.binary = b''
        self.errors = []
        self.warnings = []
        self.result = {'asset': str(path), 'errors': self.errors, 'warnings': self.warnings,
                       'accessors': [], 'primitives': [], 'images': [], 'bounds_local': None,
                       'limitations': ['Bounds are mesh-local; node transforms, scene instances and animation are not applied.',
                                       'No engine import, visual assessment, UV overlap, manifold or performance validation.',
                                       'Compressed geometry and external buffers are not decoded.']}

    def error(self, message): self.errors.append(str(message))
    def warn(self, message): self.warnings.append(str(message))

    def read(self):
        data = self.path.read_bytes()
        self.result.update(size_bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
        if len(data) < 12: raise ValueError('GLB header truncated')
        magic, version, total = struct.unpack_from('<4sII', data)
        if magic != b'glTF' or version != 2: raise ValueError('Not a glTF 2.0 GLB')
        if total != len(data): raise ValueError(f'GLB declared length {total} != actual {len(data)}')
        chunks, offset = [], 12
        while offset < len(data):
            if offset + 8 > len(data): raise ValueError('Truncated chunk header')
            size, kind = struct.unpack_from('<I4s', data, offset)
            offset += 8
            if size % 4 or offset + size > len(data): raise ValueError('Invalid chunk length or alignment')
            chunks.append((kind, data[offset:offset+size]))
            offset += size
        if not chunks or chunks[0][0] != b'JSON' or sum(k == b'JSON' for k, _ in chunks) != 1:
            raise ValueError('GLB must start with exactly one JSON chunk')
        if sum(k == b'BIN\0' for k, _ in chunks) > 1: raise ValueError('Multiple BIN chunks')
        if any(k == b'BIN\0' for k, _ in chunks[2:]): raise ValueError('BIN chunk must immediately follow JSON')
        self.doc = json.loads(chunks[0][1].decode('utf-8').rstrip(' \t\r\n\0'))
        self.binary = next((v for k, v in chunks if k == b'BIN\0'), b'')
        self.result['chunks'] = [{'type': k.decode('ascii', 'replace'), 'bytes': len(v)} for k, v in chunks]
        if self.doc.get('asset', {}).get('version') != '2.0': self.error('asset.version is not 2.0')
        buffers = self.doc.get('buffers', [])
        for i, b in enumerate(buffers):
            if i != 0 or 'uri' in b:
                self.error(f'buffer {i}: external or additional buffer unsupported')
            elif b.get('byteLength', -1) > len(self.binary) or len(self.binary) - b.get('byteLength', 0) > 3:
                self.error(f'buffer {i}: BIN byteLength mismatch')
        for extension in self.doc.get('extensionsRequired', []):
            self.warn(f'Required extension not validated: {extension}')

    def view_bytes(self, idx):
        v = self.doc['bufferViews'][idx]
        if v.get('buffer') != 0: raise ValueError('external bufferView unsupported')
        start, length = v.get('byteOffset', 0), v['byteLength']
        declared = self.doc.get('buffers', [{}])[0].get('byteLength', 0)
        if start < 0 or length < 0 or start + length > declared or start + length > len(self.binary):
            raise ValueError('bufferView outside buffer')
        return self.binary[start:start+length], v

    def accessor(self, idx):
        a = self.doc['accessors'][idx]
        ctype = a['componentType']; fmt, size = COMP[ctype]
        n = WIDTH[a['type']]; count = a['count']
        if not isinstance(count, int) or count < 0: raise ValueError('invalid count')
        # Matrix columns with 1- or 2-byte components are 4-byte aligned in glTF.
        dim = int(a['type'][-1]) if a['type'].startswith('MAT') else 0
        col = ((dim * size + 3) // 4 * 4) if dim else 0
        offsets = [c * col + r * size for c in range(dim) for r in range(dim)] if dim else [i * size for i in range(n)]
        packed = dim * col if dim else n * size
        def unpack(blob, pos):
            return tuple(struct.unpack_from('<' + fmt, blob, pos + off)[0] for off in offsets)
        if 'bufferView' in a:
            blob, view = self.view_bytes(a['bufferView'])
            off, stride = a.get('byteOffset', 0), view.get('byteStride', packed)
            if off < 0 or off % size or stride < packed or stride % size or (count and off + (count-1)*stride + packed > len(blob)):
                raise ValueError('accessor offset/stride/range invalid')
            values = [unpack(blob, off + i*stride) for i in range(count)]
        else:
            if a.get('byteOffset', 0): raise ValueError('byteOffset without bufferView')
            values = [tuple(0 for _ in range(n)) for _ in range(count)]
        if 'sparse' in a:
            s = a['sparse']; sc = s['count']; si = s['indices']; sv = s['values']
            if not 0 <= sc <= count: raise ValueError('invalid sparse count')
            if si['componentType'] not in (5121, 5123, 5125): raise ValueError('invalid sparse index component')
            ifmt, isize = COMP[si['componentType']]
            ib, _ = self.view_bytes(si['bufferView']); vb, _ = self.view_bytes(sv['bufferView'])
            io_, vo = si.get('byteOffset', 0), sv.get('byteOffset', 0)
            if io_ < 0 or vo < 0 or io_ % isize or vo % size or io_+sc*isize > len(ib) or vo+sc*packed > len(vb): raise ValueError('sparse range invalid')
            indices = [struct.unpack_from('<'+ifmt, ib, io_+i*isize)[0] for i in range(sc)]
            if indices != sorted(set(indices)) or any(i >= count for i in indices): raise ValueError('sparse indices invalid')
            for j, index in enumerate(indices): values[index] = unpack(vb, vo+j*packed)
        return a, values

    def run(self):
        self.read()
        decoded = {}
        for i, a in enumerate(self.doc.get('accessors', [])):
            try:
                _, vals = self.accessor(i); decoded[i] = vals
                bad = sum(not math.isfinite(x) for row in vals for x in row)
                if bad: self.error(f'accessor {i}: {bad} non-finite components')
                self.result['accessors'].append({'index': i, 'type': a.get('type'), 'componentType': a.get('componentType'), 'count': len(vals), 'nonfinite': bad})
                if vals and not bad:
                    for key, op in [('min', min), ('max', max)]:
                        if key in a:
                            measured = [op(row[j] for row in vals) for j in range(len(vals[0]))]
                            if len(a[key]) != len(measured) or any(not math.isclose(x, y, rel_tol=1e-5, abs_tol=1e-6) for x, y in zip(a[key], measured)):
                                self.error(f'accessor {i}: declared {key} differs from data')
            except (KeyError, IndexError, TypeError, ValueError, struct.error, OverflowError) as e:
                self.error(f'accessor {i}: {e}')
        bounds = []
        for mi, mesh in enumerate(self.doc.get('meshes', [])):
            for pi, p in enumerate(mesh.get('primitives', [])):
                label = f'mesh {mi} primitive {pi}'; attrs = p.get('attributes', {}); pos = decoded.get(attrs.get('POSITION'))
                item = {'mesh': mi, 'primitive': pi, 'mode': p.get('mode', 4), 'attributes': attrs}
                self.result['primitives'].append(item)
                if pos is None or any(len(x) != 3 for x in pos):
                    self.error(f'{label}: missing or invalid POSITION'); continue
                if pos and all(math.isfinite(x) for v in pos for x in v): bounds.extend(pos)
                for name, ai in attrs.items():
                    vals = decoded.get(ai)
                    if vals is None: self.error(f'{label}: {name} accessor invalid'); continue
                    if len(vals) != len(pos): self.error(f'{label}: {name} count differs from POSITION')
                    expected = 3 if name == 'NORMAL' else 4 if name == 'TANGENT' else 2 if name.startswith('TEXCOORD_') else None
                    if expected and any(len(v) != expected for v in vals): self.error(f'{label}: {name} has wrong vector size'); continue
                    if name in ('NORMAL', 'TANGENT'):
                        invalid = sum(1 for v in vals if not all(math.isfinite(x) for x in v) or abs(math.sqrt(sum(x*x for x in v[:3])) - 1) > 0.02 or (name == 'TANGENT' and abs(abs(v[3])-1) > 0.02))
                        item[name.lower()+'_invalid'] = invalid
                        if invalid: self.warn(f'{label}: {invalid} non-unit or invalid {name} vectors')
                if 'NORMAL' not in attrs: self.warn(f'{label}: NORMAL absent')
                if not any(k.startswith('TEXCOORD_') for k in attrs): self.warn(f'{label}: UV absent')
                if 'TANGENT' not in attrs: self.warn(f'{label}: TANGENT absent')
                if 'indices' in p:
                    ai = p['indices']; accessor = self.doc.get('accessors', [])[ai] if isinstance(ai, int) and 0 <= ai < len(self.doc.get('accessors', [])) else {}
                    iv = decoded.get(ai)
                    if not iv or accessor.get('type') != 'SCALAR' or accessor.get('componentType') not in (5121, 5123, 5125): self.error(f'{label}: invalid indices accessor'); continue
                    indices = [v[0] for v in iv]
                else: indices = list(range(len(pos)))
                invalid = sum(i < 0 or i >= len(pos) for i in indices)
                item.update(vertices=len(pos), indices=len(indices), indices_out_of_range=invalid)
                if invalid: self.error(f'{label}: {invalid} indices out of range'); continue
                mode = p.get('mode', 4)
                if mode == 4:
                    if len(indices) % 3: self.error(f'{label}: triangle indices not divisible by 3')
                    tris = [indices[i:i+3] for i in range(0, len(indices)-2, 3)]
                elif mode == 5: tris = [indices[i:i+3] for i in range(len(indices)-2)]
                elif mode == 6: tris = [[indices[0], indices[i], indices[i+1]] for i in range(1, len(indices)-1)] if indices else []
                else:
                    self.warn(f'{label}: non-triangle mode {mode}; degeneracy not checked'); continue
                degenerate = 0
                for a, b, c in tris:
                    u = [pos[b][j]-pos[a][j] for j in range(3)]; v = [pos[c][j]-pos[a][j] for j in range(3)]
                    cross = (u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0])
                    if len({a,b,c}) < 3 or sum(x*x for x in cross) <= 1e-24: degenerate += 1
                item.update(triangles=len(tris), degenerate_triangles=degenerate)
                if degenerate: self.warn(f'{label}: {degenerate} degenerate triangles (cross-product squared <= 1e-24)')
        if bounds:
            self.result['bounds_local'] = {'min': [min(v[j] for v in bounds) for j in range(3)], 'max': [max(v[j] for v in bounds) for j in range(3)]}
        for i, image in enumerate(self.doc.get('images', [])):
            try:
                if 'bufferView' in image: blob, _ = self.view_bytes(image['bufferView'])
                elif image.get('uri', '').startswith('data:'):
                    header, payload = image['uri'].split(',', 1)
                    if ';base64' not in header: raise ValueError('non-base64 data URI unsupported')
                    blob = base64.b64decode(payload, validate=True)
                else: raise ValueError('external image unsupported')
                from PIL import Image
                with Image.open(io.BytesIO(blob)) as img:
                    img.load(); info = {'index': i, 'format': img.format, 'size': list(img.size), 'mode': img.mode, 'bytes': len(blob)}
                self.result['images'].append(info)
            except ImportError: self.error('Pillow unavailable: images not decoded'); break
            except Exception as e: self.error(f'image {i}: decode failed: {e}')
        self.result['status'] = 'FAIL' if self.errors else 'WARN' if self.warnings else 'PASS'
        return self.result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('glb', nargs='?', type=Path, default=DEFAULT_GLB)
    parser.add_argument('--report', type=Path, default=DEFAULT_REPORT)
    args = parser.parse_args()
    audit = Audit(args.glb)
    try: report = audit.run()
    except Exception as e:
        audit.error(f'Cannot complete audit: {type(e).__name__}: {e}')
        audit.result['status'] = 'FAIL'; report = audit.result
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + '\n', encoding='utf-8')
    print(f"{report['status']}: {args.glb} | {len(audit.errors)} errors, {len(audit.warnings)} warnings | {args.report}")
    return 1 if audit.errors else 0

if __name__ == '__main__': sys.exit(main())
