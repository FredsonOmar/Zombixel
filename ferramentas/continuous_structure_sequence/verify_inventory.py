"""Parent-owned inventory reconciliation; does not build or poll worker assets.

Run after the production completion notice. This is container/inventory evidence,
not geometry, visual, Godot or gameplay acceptance.
"""
from pathlib import Path
import argparse
import hashlib
import json
import struct

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / 'ferramentas/local_railway_station/continuous-batch.json'
OUT = ROOT / 'output/continuous-structure-sequence'


def inspect_glb(raw):
    if len(raw) < 20:
        raise ValueError('Truncated GLB header')
    magic, version, length = struct.unpack_from('<4sII', raw)
    if magic != b'glTF' or version != 2 or length != len(raw):
        raise ValueError('Invalid GLB magic, version or declared length')
    cursor, chunks = 12, []
    while cursor < length:
        if cursor + 8 > length:
            raise ValueError('Truncated chunk header')
        size, kind = struct.unpack_from('<I4s', raw, cursor)
        cursor += 8
        if size % 4 or cursor + size > length:
            raise ValueError('Invalid chunk alignment or bounds')
        chunks.append((kind, raw[cursor:cursor + size]))
        cursor += size
    if not chunks or chunks[0][0] != b'JSON':
        raise ValueError('First GLB chunk is not JSON')
    if sum(kind == b'JSON' for kind, _ in chunks) != 1:
        raise ValueError('Expected one JSON chunk')
    doc = json.loads(chunks[0][1])
    meshes, accessors = doc.get('meshes', []), doc.get('accessors', [])
    primitives, triangles = 0, 0
    for mesh in meshes:
        for primitive in mesh.get('primitives', []):
            if primitive.get('mode', 4) != 4:
                raise ValueError('Inventory expects triangle-list primitives')
            attrs = primitive.get('attributes', {})
            if not {'POSITION', 'NORMAL', 'TANGENT', 'TEXCOORD_0'} <= attrs.keys():
                raise ValueError('Required geometry attributes missing')
            count = accessors[primitive['indices']]['count'] if 'indices' in primitive else accessors[attrs['POSITION']]['count']
            if count <= 0 or count % 3:
                raise ValueError('Invalid triangle index/vertex count')
            triangles += count // 3
            primitives += 1
    if not meshes or triangles == 0:
        raise ValueError('Empty renderable inventory')
    return {'meshes': len(meshes), 'primitives': primitives, 'triangles': triangles, 'embedded_image_entries': len(doc.get('images', []))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, default=MANIFEST)
    parser.add_argument('--output', type=Path, default=OUT)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding='utf-8'))
    items = manifest['items']
    if not items or len({item['id'] for item in items}) != len(items):
        raise ValueError('Manifest empty or duplicate IDs')
    rows, errors, missing = [], [], []
    for item in items:
        row = {'id': item['id'], 'label': item['label'], 'model': item['model']}
        rows.append(row)
        try:
            claim = json.loads((ROOT / 'ferramentas' / item['id'] / 'ownership.json').read_text(encoding='utf-8'))
            if claim['owner'] != manifest['owner'] or claim['asset_id'] != item['id']:
                raise ValueError('Production ownership mismatch')
            model = ROOT / item['model']
            raw = model.read_bytes()
            meta = json.loads(model.with_suffix('.asset.json').read_text(encoding='utf-8'))
            row.update(inspect_glb(raw))
            row.update(sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw))
            if row['sha256'] != meta['sha256']:
                raise ValueError('Metadata hash differs from current model')
            for field in ('meshes', 'triangles'):
                if row[field] != meta[field]:
                    raise ValueError(f'Metadata {field} mismatch')
            row['status'] = 'inventory_verified'
        except FileNotFoundError as exc:
            row['status'] = 'missing'
            missing.append({'id': item['id'], 'reason': str(exc)})
        except (ValueError, KeyError, IndexError, struct.error) as exc:
            row['status'] = 'failed'
            errors.append({'id': item['id'], 'reason': str(exc)})
    baseline = json.loads((OUT / 'preservation-baseline.json').read_text(encoding='utf-8'))
    preservation = []
    for relative, expected in baseline.items():
        actual = hashlib.sha256((ROOT / relative).read_bytes()).hexdigest()
        preservation.append({'path': relative, 'sha256': actual, 'unchanged': actual == expected})
        if actual != expected:
            errors.append({'protected': relative, 'reason': 'Protected model changed'})
    result = {'scope': 'container_and_inventory_only_not_visual_or_gameplay_acceptance', 'manifest_designs': len(items), 'rows': rows, 'missing': missing, 'errors': errors, 'preservation': preservation, 'all_inventory_verified': not missing and not errors}
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / 'inventory-reconciliation.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if errors else 2 if missing else 0


if __name__ == '__main__':
    raise SystemExit(main())
