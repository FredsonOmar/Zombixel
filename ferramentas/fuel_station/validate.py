#!/usr/bin/env python3
"""Independent offline GLB 2.0 audit. Requires Pillow; no Godot or build scripts.
Derived from ferramentas/soviet_housing/validate.py; image decoding and tangent/UV checks added.

Usage: python validate.py --report report.json model1.glb model2.glb
The report is overwritten. Exit 0 = no errors, 1 = validation errors, 2 = CLI/I/O error.
Not a replacement for the Khronos validator, engine import, or visual review.
"""
import argparse
import base64
import json
import math
import struct
import sys
import zlib
import io
from PIL import Image, ImageFile
ImageFile.LOAD_TRUNCATED_IMAGES = False
from pathlib import Path
from urllib.parse import unquote, urlparse

COMP = {5120: ('b', 1), 5121: ('B', 1), 5122: ('h', 2), 5123: ('H', 2), 5125: ('I', 4), 5126: ('f', 4)}
SHAPES = {'SCALAR': (1, 1), 'VEC2': (1, 2), 'VEC3': (1, 3), 'VEC4': (1, 4), 'MAT2': (2, 2), 'MAT3': (3, 3), 'MAT4': (4, 4)}


class Audit:
    def __init__(self, path):
        self.path = path
        self.errors, self.warnings = [], []
        self.stats = {'meshes': 0, 'primitives': 0, 'triangles': 0, 'degenerate_triangles': 0, 'images': 0}
        self.doc, self.buffers, self.views, self.cache = {}, [], [], {}

    def error(self, text):
        self.errors.append(str(text))

    def warn(self, text):
        self.warnings.append(str(text))

    @staticmethod
    def integer(value, minimum=0):
        return isinstance(value, int) and not isinstance(value, bool) and value >= minimum

    def read_uri(self, uri):
        if uri.startswith('data:'):
            header, data = uri.split(',', 1)
            return base64.b64decode(data, validate=True) if header.endswith(';base64') else unquote(data).encode('latin1')
        parts = urlparse(uri)
        if parts.scheme or parts.netloc or parts.query or parts.fragment:
            raise ValueError('external network or non-file URI not supported')
        return (self.path.parent / unquote(parts.path)).read_bytes()

    def container(self):
        raw = self.path.read_bytes()
        if len(raw) < 20:
            raise ValueError('GLB header/chunks truncated')
        magic, version, size = struct.unpack_from('<4sII', raw)
        if magic != b'glTF' or version != 2 or size != len(raw):
            raise ValueError('invalid GLB magic, version, or declared length')
        pos, chunks = 12, []
        while pos < len(raw):
            if pos + 8 > len(raw):
                raise ValueError('truncated chunk header')
            length, kind = struct.unpack_from('<I4s', raw, pos)
            pos += 8
            if length % 4 or pos + length > len(raw):
                raise ValueError('invalid chunk length/alignment')
            chunks.append((kind, raw[pos:pos + length]))
            pos += length
        if not chunks or chunks[0][0] != b'JSON' or sum(k == b'JSON' for k, _ in chunks) != 1:
            raise ValueError('GLB must start with exactly one JSON chunk')
        if sum(k == b'BIN\0' for k, _ in chunks) > 1 or any(k == b'BIN\0' and i != 1 for i, (k, _) in enumerate(chunks)):
            raise ValueError('invalid BIN chunk placement/count')
        self.doc = json.loads(chunks[0][1].decode('utf-8'))
        if not isinstance(self.doc, dict) or self.doc.get('asset', {}).get('version') != '2.0':
            raise ValueError('asset.version must be 2.0')
        for k, _ in chunks:
            if k not in (b'JSON', b'BIN\0'):
                self.warn('unknown GLB chunk ignored: ' + repr(k))
        binary = chunks[1][1] if len(chunks) > 1 and chunks[1][0] == b'BIN\0' else None
        for i, item in enumerate(self.doc.get('buffers', [])):
            length = item.get('byteLength')
            if not self.integer(length, 1):
                raise ValueError(f'buffer {i}: invalid byteLength')
            data = self.read_uri(item['uri']) if 'uri' in item else binary if i == 0 else None
            if data is None or len(data) < length:
                raise ValueError(f'buffer {i}: missing/truncated data')
            if 'uri' not in item and (len(data) - length > 3 or any(data[length:])):
                self.error(f'buffer {i}: invalid BIN padding')
            self.buffers.append(data[:length])
        if binary is not None and not self.doc.get('buffers'):
            self.error('BIN chunk has no buffer')
        required = self.doc.get('extensionsRequired', [])
        if required:
            self.warn('Required extensions are not validated: ' + ', '.join(map(str, required)))

    def make_views(self):
        for i, v in enumerate(self.doc.get('bufferViews', [])):
            try:
                b, offset, length = v['buffer'], v.get('byteOffset', 0), v['byteLength']
                stride = v.get('byteStride')
                if not self.integer(b) or b >= len(self.buffers) or not self.integer(offset) or not self.integer(length, 1) or offset + length > len(self.buffers[b]):
                    raise ValueError('invalid buffer, offset or length')
                if stride is not None and (not self.integer(stride, 4) or stride > 252 or stride % 4):
                    raise ValueError('invalid byteStride')
                self.views.append((self.buffers[b][offset:offset + length], offset, stride))
            except (KeyError, TypeError, ValueError) as exc:
                self.error(f'bufferView {i}: {exc}')
                self.views.append(None)

    def view(self, index):
        if not self.integer(index) or index >= len(self.views) or self.views[index] is None:
            raise ValueError('invalid bufferView reference')
        return self.views[index]

    def accessor(self, index):
        if index in self.cache:
            return self.cache[index]
        accessors = self.doc.get('accessors', [])
        if not self.integer(index) or index >= len(accessors):
            raise ValueError('invalid accessor reference')
        a = accessors[index]
        ct, shape, count = a['componentType'], a['type'], a['count']
        if ct not in COMP or shape not in SHAPES or not self.integer(count, 1):
            raise ValueError('invalid componentType/type/count')
        fmt, size = COMP[ct]
        cols, rows = SHAPES[shape]
        column_stride = ((rows * size + 3) // 4 * 4) if cols > 1 else rows * size
        offsets = [c * column_stride + r * size for c in range(cols) for r in range(rows)]
        element_size = cols * column_stride
        def decode(view_id, offset, n, component_fmt, component_size, component_offsets, elem_size, use_stride=True):
            data, absolute, stride = self.view(view_id)
            stride = (stride or elem_size) if use_stride else elem_size
            if not self.integer(offset) or offset % component_size or (absolute + offset) % component_size or stride < elem_size or stride % component_size:
                raise ValueError('misaligned accessor or invalid stride')
            if n and offset + (n - 1) * stride + elem_size > len(data):
                raise ValueError('accessor exceeds bufferView')
            return [tuple(struct.unpack_from('<' + component_fmt, data, offset + i * stride + x)[0] for x in component_offsets) for i in range(n)]
        if 'bufferView' in a:
            values = decode(a['bufferView'], a.get('byteOffset', 0), count, fmt, size, offsets, element_size)
        else:
            if a.get('byteOffset', 0):
                raise ValueError('byteOffset without bufferView')
            values = [tuple(0 for _ in offsets) for _ in range(count)]
        if 'sparse' in a:
            s = a['sparse']; n = s['count']; inds = s['indices']; vals = s['values']
            if not self.integer(n, 1) or n > count or inds['componentType'] not in (5121, 5123, 5125):
                raise ValueError('invalid sparse count or indices type')
            fi, si = COMP[inds['componentType']]
            indices = [x[0] for x in decode(inds['bufferView'], inds.get('byteOffset', 0), n, fi, si, [0], si, False)]
            if any(x >= count for x in indices) or any(x >= y for x, y in zip(indices, indices[1:])):
                raise ValueError('sparse indices out of range or not strictly increasing')
            replacements = decode(vals['bufferView'], vals.get('byteOffset', 0), n, fmt, size, offsets, element_size, False)
            for i, value in zip(indices, replacements):
                values[i] = value
        if any(not math.isfinite(x) for row in values for x in row):
            raise ValueError('non-finite accessor values')
        for bound in ('min', 'max'):
            if bound in a:
                declared = a[bound]
                if not isinstance(declared, list) or len(declared) != len(offsets) or any(not isinstance(x, (int, float)) or isinstance(x, bool) or not math.isfinite(x) for x in declared):
                    raise ValueError(f'invalid {bound}')
                actual = [getattr(__builtins__, bound)(row[j] for row in values) if not isinstance(__builtins__, dict) else __builtins__[bound](row[j] for row in values) for j in range(len(offsets))]
                if any(not math.isclose(x, y, rel_tol=1e-5, abs_tol=1e-6) for x, y in zip(actual, declared)):
                    self.error(f'accessor {index}: declared {bound} differs from data')
        self.cache[index] = (a, values)
        return self.cache[index]

    def geometry(self):
        for i in range(len(self.doc.get('accessors', []))):
            try:
                self.accessor(i)
            except (KeyError, IndexError, TypeError, ValueError, struct.error, OverflowError) as exc:
                self.error(f'accessor {i}: {exc}')
        meshes = self.doc.get('meshes', [])
        self.stats['meshes'] = len(meshes)
        for mi, mesh in enumerate(meshes):
            for pi, p in enumerate(mesh.get('primitives', [])):
                label = f'mesh {mi} primitive {pi}'
                self.stats['primitives'] += 1
                try:
                    attrs = p['attributes']
                    if 'POSITION' not in attrs:
                        raise ValueError('missing POSITION (compressed geometry is not decoded)')
                    pa, positions = self.accessor(attrs['POSITION'])
                    if pa['type'] != 'VEC3' or pa['componentType'] != 5126:
                        raise ValueError('POSITION must be FLOAT VEC3 (quantization extensions not supported)')
                    if 'min' not in pa or 'max' not in pa:
                        self.error(label + ': POSITION missing min/max')
                    for semantic, ai in attrs.items():
                        a, data = self.accessor(ai)
                        if len(data) != len(positions):
                            self.error(f'{label}: {semantic} count differs from POSITION')
                        if semantic == 'NORMAL':
                            if a['type'] != 'VEC3' or a['componentType'] != 5126:
                                self.error(label + ': NORMAL must be FLOAT VEC3 (quantization not supported)')
                            else:
                                bad = sum(abs(math.sqrt(sum(x*x for x in n)) - 1.0) > 0.01 for n in data)
                                if bad:
                                    self.error(f'{label}: {bad} normals are not unit length (tolerance 0.01)')
                    for semantic, ai in attrs.items():
                        a, data = self.accessor(ai)
                        if semantic == 'TANGENT':
                            if a['type'] != 'VEC4' or a['componentType'] != 5126:
                                self.error(label + ': TANGENT must be FLOAT VEC4')
                            else:
                                bad = sum(abs(math.sqrt(sum(x*x for x in t[:3])) - 1) > 0.01 or abs(abs(t[3])-1) > 1e-6 for t in data)
                                if bad: self.error(f'{label}: {bad} invalid tangent vectors or handedness')
                                if 'NORMAL' in attrs:
                                    normals = self.accessor(attrs['NORMAL'])[1]
                                    if len(normals) == len(data):
                                        bad = sum(abs(sum(n[j]*t[j] for j in range(3))) > 0.01 for n,t in zip(normals,data))
                                        if bad: self.error(f'{label}: {bad} tangents not orthogonal to normals')
                        elif semantic.startswith('TEXCOORD_'):
                            if a['type'] != 'VEC2' or not (a['componentType'] == 5126 or (a['componentType'] in (5121,5123) and a.get('normalized') is True)):
                                self.error(label + f': {semantic} must be FLOAT or normalized unsigned integer VEC2')
                    if 'TANGENT' not in attrs: self.warn(label + ': no TANGENT attribute')
                    if not any(x.startswith('TEXCOORD_') for x in attrs): self.warn(label + ': no TEXCOORD attribute')
                    if 'NORMAL' not in attrs:
                        self.warn(label + ': no NORMAL attribute')
                    if 'indices' in p:
                        ia, iv = self.accessor(p['indices'])
                        if ia['type'] != 'SCALAR' or ia['componentType'] not in (5121, 5123, 5125):
                            raise ValueError('indices must be unsigned integer SCALAR')
                        indices = [x[0] for x in iv]
                        if any(x >= len(positions) for x in indices):
                            raise ValueError('index out of POSITION range')
                    else:
                        indices = list(range(len(positions)))
                    mode = p.get('mode', 4)
                    if mode not in range(7):
                        raise ValueError('invalid primitive mode')
                    if mode == 4:
                        if len(indices) % 3:
                            self.error(label + ': triangle index count not divisible by 3')
                        triangles = zip(indices[0::3], indices[1::3], indices[2::3])
                    elif mode == 5:
                        triangles = ((indices[i], indices[i+1], indices[i+2]) for i in range(len(indices)-2))
                    elif mode == 6:
                        triangles = ((indices[0], indices[i], indices[i+1]) for i in range(1, len(indices)-1))
                    else:
                        self.warn(label + ': non-triangle mode, degeneracy not checked')
                        triangles = ()
                    degenerate = 0
                    for a, b, c in triangles:
                        self.stats['triangles'] += 1
                        u = [positions[b][j] - positions[a][j] for j in range(3)]
                        v = [positions[c][j] - positions[a][j] for j in range(3)]
                        cross = (u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0])
                        if a == b or b == c or a == c or sum(x*x for x in cross) <= 1e-24:
                            degenerate += 1
                    self.stats['degenerate_triangles'] += degenerate
                    if degenerate:
                        self.error(f'{label}: {degenerate} degenerate triangles (cross-product squared <= 1e-24)')
                except (KeyError, IndexError, TypeError, ValueError, struct.error, OverflowError) as exc:
                    self.error(f'{label}: {exc}')

    def images(self):
        images = self.doc.get('images', [])
        self.stats['images'] = len(images)
        self.stats['decoded_images'] = 0
        self.stats['image_details'] = []
        for i, image in enumerate(images):
            try:
                if ('uri' in image) == ('bufferView' in image):
                    raise ValueError('must have exactly one of uri or bufferView')
                if 'uri' in image:
                    data = self.read_uri(image['uri'])
                else:
                    data = self.view(image['bufferView'])[0]
                    if 'mimeType' not in image: raise ValueError('bufferView image requires mimeType')
                with Image.open(io.BytesIO(data)) as im:
                    fmt, dimensions = im.format, list(im.size)
                    if fmt not in ('PNG', 'JPEG'): raise ValueError('unsupported image format: ' + str(fmt))
                    mime = image.get('mimeType')
                    if mime and mime != {'PNG': 'image/png', 'JPEG': 'image/jpeg'}[fmt]: raise ValueError('MIME does not match image')
                    im.verify()
                with Image.open(io.BytesIO(data)) as im:
                    im.load()
                self.stats['decoded_images'] += 1
                self.stats['image_details'].append({'index': i, 'format': fmt, 'dimensions': dimensions})
            except Exception as exc:
                self.error(f'image {i}: decode failed: {exc}')

    def run(self):
        try:
            self.container()
            self.make_views()
            self.geometry()
            self.images()
        except (OSError, KeyError, IndexError, TypeError, ValueError, struct.error, UnicodeError, OverflowError) as exc:
            self.error(f'validation aborted: {exc}')
        return {'path': str(self.path), 'status': 'rejected' if self.errors else 'warnings' if self.warnings else 'passed', 'errors': self.errors, 'warnings': self.warnings, 'statistics': self.stats}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path, default=Path(r'C:/Projects/jogo godot 2/output/fuel-station/validation.json'), help='JSON output file (overwritten)')
    parser.add_argument('glb', nargs='*', type=Path, default=[Path(r'C:/Projects/jogo godot 2/assets/environment_3d/fuel_station/fuel_station.glb')], help='one or more GLB files')
    args = parser.parse_args()
    if any(args.report.resolve() == p.resolve() for p in args.glb):
        parser.error('report must not overwrite an input GLB')
    report = {'validator': 'fuel-station-independent-glb-audit', 'version': 1, 'limitations': ['Not a full glTF schema or extension validator', 'PNG/JPEG images decoded with Pillow; extensions and GPU formats are not supported', 'No engine import or visual verification', 'Degeneracy uses an absolute coordinate-space tolerance'], 'assets': [Audit(p).run() for p in args.glb]}
    try:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    except OSError as exc:
        print(f'Cannot write report: {exc}', file=sys.stderr)
        return 2
    for asset in report['assets']:
        print(f"{asset['status']}: {asset['path']} ({len(asset['errors'])} errors, {len(asset['warnings'])} warnings)")
    return 1 if any(a['errors'] for a in report['assets']) else 0


if __name__ == '__main__':
    sys.exit(main())
