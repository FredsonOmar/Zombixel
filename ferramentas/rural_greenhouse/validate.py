#!/usr/bin/env python3
"""Audit the exported rural greenhouse GLB; does not modify the asset.

Run: python -B ferramentas/rural_greenhouse/validate.py
Requires Pillow. Report defaults to output/rural-greenhouse/validation.json.
"""
import argparse
import importlib.util
import io
import json
import math
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ASSET = ROOT / 'assets/environment_3d/rural_greenhouse/estufa_rural.glb'
DEFAULT_REPORT = ROOT / 'output/rural-greenhouse/validation.json'


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


Audit = load_module('housing_audit', ROOT / 'ferramentas/soviet_housing/validate.py').Audit
tangents = load_module('tangent_check', ROOT / 'ferramentas/structure_completion_batch/tangent_check.py')


class SafeAudit(Audit):
    def read_uri(self, uri):
        if not isinstance(uri, str):
            raise ValueError('URI must be a string')
        if not uri.startswith('data:'):
            parts = urlparse(uri)
            if parts.scheme or parts.netloc or parts.query or parts.fragment:
                raise ValueError('network or non-file URI rejected')
            root = self.path.parent.resolve()
            target = (root / unquote(parts.path)).resolve()
            if not target.is_relative_to(root):
                raise ValueError('URI outside asset directory rejected')
        return super().read_uri(uri)


def inspect(path):
    from PIL import Image
    audit = SafeAudit(path)
    result = audit.run()
    errors = audit.errors
    image_details = []
    for i, image in enumerate(audit.doc.get('images', [])):
        try:
            if ('uri' in image) == ('bufferView' in image):
                raise ValueError('expected exactly one image source')
            data = audit.read_uri(image['uri']) if 'uri' in image else audit.view(image['bufferView'])[0]
            with Image.open(io.BytesIO(data)) as decoded:
                fmt, size, mode = decoded.format, decoded.size, decoded.mode
                decoded.load()
                image_details.append({'index': i, 'format': fmt, 'size': list(size), 'mode': mode, 'decoded': True})
        except Exception as exc:
            errors.append(f'image {i}: full Pillow decode failed: {exc}')
            image_details.append({'index': i, 'decoded': False, 'error': str(exc)})
    # Structural checker warns that it did not fully decode; retain that truth and
    # report the independent Pillow decode separately.
    attribute_summary = {'primitives_checked': 0, 'errors': []}
    for mi, mesh in enumerate(audit.doc.get('meshes', [])):
        for pi, prim in enumerate(mesh.get('primitives', [])):
            label = f'mesh {mi} primitive {pi}'
            attribute_summary['primitives_checked'] += 1
            try:
                attrs = prim['attributes']
                for key, shape in [('NORMAL', 'VEC3'), ('TANGENT', 'VEC4'), ('TEXCOORD_0', 'VEC2')]:
                    a, values = audit.accessor(attrs[key])
                    if a['type'] != shape or (key != 'TEXCOORD_0' and a['componentType'] != 5126):
                        raise ValueError(f'{key} has invalid type')
                    if key == 'TEXCOORD_0' and not (a['componentType'] == 5126 or (a['componentType'] in (5121, 5123) and a.get('normalized') is True)):
                        raise ValueError('TEXCOORD_0 must be FLOAT or normalized unsigned integer')
                normals = audit.accessor(attrs['NORMAL'])[1]
                ts = audit.accessor(attrs['TANGENT'])[1]
                if len(normals) != len(ts):
                    raise ValueError('normal/tangent count mismatch')
                for n, t in zip(normals, ts):
                    length = math.sqrt(sum(x*x for x in t[:3]))
                    if abs(length - 1) > .01 or abs(sum(n[k]*t[k] for k in range(3))) > .01 or abs(abs(t[3]) - 1) > 1e-6:
                        raise ValueError('tangents must be unit, orthogonal to normal, with w = +/-1')
            except (KeyError, IndexError, TypeError, ValueError, OverflowError) as exc:
                attribute_summary['errors'].append(f'{label}: {exc}')
    errors.extend(attribute_summary['errors'])
    try:
        tangent_result = tangents.audit_tangent_basis(audit)
        if not tangent_result['passed']:
            errors.append('tangent basis audit failed; see tangent_basis')
    except Exception as exc:
        tangent_result = {'passed': False, 'error': str(exc)}
        errors.append(f'tangent basis audit could not complete: {exc}')
    materials = []
    for i, material in enumerate(audit.doc.get('materials', [])):
        name = material.get('name', '')
        if any(word in name.casefold() for word in ('glass', 'vidro', 'glazing')):
            pbr = material.get('pbrMetallicRoughness', {})
            color = pbr.get('baseColorFactor', [1, 1, 1, 1])
            mode = material.get('alphaMode', 'OPAQUE')
            materials.append({'index': i, 'name': name, 'alphaMode': mode, 'baseColorFactor': color, 'baseColorTexture': pbr.get('baseColorTexture'), 'doubleSided': material.get('doubleSided', False)})
            if mode not in ('BLEND', 'MASK'):
                errors.append(f'glass material {i} ({name}): alphaMode is {mode}, not BLEND or MASK')
            elif mode == 'BLEND' and isinstance(color, list) and len(color) == 4 and color[3] >= 1 and 'baseColorTexture' not in pbr:
                errors.append(f'glass material {i} ({name}): BLEND has fully opaque factor and no alpha texture')
    if not materials:
        errors.append('no glass material identified by name (glass, vidro or glazing); inspect naming')
    if not audit.stats['primitives']:
        errors.append('no mesh primitives audited')
    result.update({'image_decode': image_details, 'attributes': attribute_summary, 'tangent_basis': tangent_result, 'glass_materials': materials,
                   'limitations': ['Not a full glTF schema or extension validator', 'Glass identification uses material names; alpha texture appearance not assessed', 'No Godot import, rendering, interaction, or visual approval', 'Tangent check expects explicit TRIANGLES and compares per-triangle direction (smooth averaged tangents may differ)']})
    result['status'] = 'rejected' if errors else 'warnings' if audit.warnings else 'passed'
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--asset', type=Path, default=DEFAULT_ASSET)
    parser.add_argument('--report', type=Path, default=DEFAULT_REPORT)
    args = parser.parse_args(argv)
    if args.report.resolve() == args.asset.resolve():
        parser.error('report must not overwrite the asset')
    try:
        import PIL  # noqa: F401
        if not args.asset.is_file():
            raise FileNotFoundError(f'asset not found: {args.asset}')
        result = inspect(args.asset)
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + '\n', encoding='utf-8')
    except (OSError, ImportError, ValueError) as exc:
        print(f'audit failed: {exc}', file=sys.stderr)
        return 2
    print(f"{result['status']}: {args.asset} ({len(result['errors'])} errors, {len(result['warnings'])} warnings); report: {args.report}")
    return 1 if result['errors'] else 0


if __name__ == '__main__':
    sys.exit(main())
