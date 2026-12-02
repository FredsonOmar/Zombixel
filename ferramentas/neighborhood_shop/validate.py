#!/usr/bin/env python3
"""Offline audit of the neighborhood shop GLB; requires Pillow.

Run from any directory: python ferramentas/neighborhood_shop/validate.py
Exit: 0 without errors, 1 validation errors, 2 missing input or I/O error.
"""
import hashlib
import importlib.util
import io
import json
import math
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT / 'assets/environment_3d/neighborhood_shop/loja_bairro.glb'
REPORT = ROOT / 'output/neighborhood-shop/validation.json'
AUDITOR = ROOT / 'ferramentas/soviet_housing/validate.py'


def mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def transform(node):
    if 'matrix' in node:
        v = node['matrix']
        if len(v) != 16 or any(k in node for k in ('translation', 'rotation', 'scale')):
            raise ValueError('invalid node matrix/TRS')
        return [[v[j * 4 + i] for j in range(4)] for i in range(4)]
    t, s = node.get('translation', [0, 0, 0]), node.get('scale', [1, 1, 1])
    x, y, z, w = node.get('rotation', [0, 0, 0, 1])
    if not math.isclose(x*x+y*y+z*z+w*w, 1, abs_tol=0.001):
        raise ValueError('non-unit node quaternion')
    r = [[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
         [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
         [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]]
    return [[r[i][j] * s[j] for j in range(3)] + [t[i]] for i in range(3)] + [[0, 0, 0, 1]]


def main():
    if not MODEL.is_file():
        print(f'Model not found: {MODEL}', file=sys.stderr)
        return 2
    spec = importlib.util.spec_from_file_location('shop_base_audit', AUDITOR)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    audit = module.Audit(MODEL)
    result = audit.run()
    errors, warnings = result['errors'], result['warnings']
    doc = audit.doc
    images = []
    for i, image in enumerate(doc.get('images', [])):
        entry = {'index': i, 'name': image.get('name'), 'embedded': 'bufferView' in image or image.get('uri', '').startswith('data:')}
        images.append(entry)
        try:
            if not entry['embedded']:
                raise ValueError('image is not embedded')
            data = audit.view(image['bufferView'])[0] if 'bufferView' in image else audit.read_uri(image['uri'])
            with Image.open(io.BytesIO(data)) as im:
                im.load()
                entry.update(format=im.format, size=list(im.size), mode=im.mode, decoded=True)
        except Exception as exc:
            entry.update(decoded=False, error=str(exc))
            errors.append(f'image {i}: Pillow decode failed: {exc}')
    # The base auditor warns about partial decoding; Pillow above does a full decode.
    result['warnings'][:] = [w for w in warnings if not ('pixels not fully decoded' in w or 'pixels not decoded' in w)]
    stats = result['statistics']
    stats.update(nodes=len(doc.get('nodes', [])), materials=len(doc.get('materials', [])), textures=len(doc.get('textures', [])), accessors=len(doc.get('accessors', [])), vertices_in_primitive_definitions=0, normals_in_primitive_definitions=0)
    for mesh in doc.get('meshes', []):
        for primitive in mesh.get('primitives', []):
            for semantic, key in [('POSITION', 'vertices_in_primitive_definitions'), ('NORMAL', 'normals_in_primitive_definitions')]:
                try:
                    if semantic in primitive.get('attributes', {}):
                        stats[key] += len(audit.accessor(primitive['attributes'][semantic])[1])
                except Exception:
                    pass  # already reported by the base audit
    bounds = None
    try:
        scenes, nodes = doc.get('scenes', []), doc.get('nodes', [])
        if not scenes:
            raise ValueError('no scene; cannot compute scene bounds')
        scene_index = doc.get('scene', 0)
        mins, maxs = [math.inf]*3, [-math.inf]*3
        count = 0
        identity = [[int(i == j) for j in range(4)] for i in range(4)]
        def visit(idx, parent, ancestors):
            nonlocal count
            if not isinstance(idx, int) or idx < 0 or idx >= len(nodes) or idx in ancestors:
                raise ValueError('invalid or cyclic scene node reference')
            node = nodes[idx]
            world = mul(parent, transform(node))
            if 'skin' in node:
                raise ValueError('skinned scene bounds not supported')
            if 'mesh' in node:
                mesh = doc['meshes'][node['mesh']]
                for primitive in mesh['primitives']:
                    if primitive.get('targets'):
                        raise ValueError('morph target bounds not supported')
                    _, vertices = audit.accessor(primitive['attributes']['POSITION'])
                    for p in vertices:
                        q = [sum(world[i][j]*p[j] for j in range(3)) + world[i][3] for i in range(3)]
                        if not all(math.isfinite(v) for v in q):
                            raise ValueError('non-finite transformed position')
                        for i in range(3):
                            mins[i] = min(mins[i], q[i]); maxs[i] = max(maxs[i], q[i])
                        count += 1
            for child in node.get('children', []):
                visit(child, world, ancestors | {idx})
        for node in scenes[scene_index].get('nodes', []):
            visit(node, identity, set())
        if not count:
            raise ValueError('scene has no accessible positions')
        bounds = {'min_xyz': mins, 'max_xyz': maxs, 'size_xyz': [maxs[i]-mins[i] for i in range(3)], 'axis_up': 'Y', 'ground_y_assumed': 0, 'lowest_point_y': mins[1], 'offset_from_assumed_ground': mins[1], 'vertices_in_scene_instances': count}
    except (ValueError, KeyError, IndexError, TypeError, OverflowError) as exc:
        warnings.append(f'scene bounds unavailable: {exc}')
    result['status'] = 'rejected' if errors else 'warnings' if warnings else 'passed'
    report = {'validator': 'neighborhood-shop-offline', 'sha256': hashlib.sha256(MODEL.read_bytes()).hexdigest(), 'file_bytes': MODEL.stat().st_size, 'asset': result, 'images': images, 'scene_bounds': bounds, 'limitations': ['Base audit is not a complete glTF schema or extension validator; compressed and quantized geometry are not supported.', 'Bounds use default scene and node transforms, all position vertices, without animation, skinning or morph targets; Y=0 is an assumption, not a required support criterion.', 'Dimensions are glTF scene units; project scale and visual placement are unverified.', 'Normal length is checked by the base audit, not winding, lighting, tangent space or normal-map interpretation.', 'Primitive counts count definitions, not draw calls or scene instances; no performance budget assumed.', 'Pillow decoding does not verify material use, UVs, visual quality or engine import.']}
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + '\n', encoding='utf-8')
    print(f"{result['status']}: {MODEL} ({len(errors)} errors, {len(warnings)} warnings); report: {REPORT}")
    return 1 if errors else 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ImportError, ValueError) as exc:
        print(f'Cannot complete validation: {exc}', file=sys.stderr)
        sys.exit(2)
