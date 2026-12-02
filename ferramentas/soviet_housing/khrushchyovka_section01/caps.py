"""Extract source-authentic external end faces for section01.

Interface: export_caps(source, output_dir) -> {'west': Path, 'east': Path}.
Place west at x=0, east at x=18, without rotation. Both origins are the
wall join plane. All external closure profiles meet local x=0. This exports faces only,
not a solid, and intentionally omits the overlapping front/rear strip ends.
The selected broad source roof faces retain their Y/Z profile and original
attributes, translated onto the actual cut plane. This is an exterior shell, not an interior.
"""
from pathlib import Path
import copy
import hashlib
import json
import struct
import numpy as np

SOURCE_SHA256 = '529ad7361eae624ac40fba7e4157db521f7cc73791424adab74b8b813877d13f'
# Exact source triangle ordinals; exterior wall end strips duplicate the broad
# gable at x=+/-27 and are deliberately omitted. Roof strip ends are omitted.
_SELECTION = {
    'west': [(1, 30, 31), (2, 14, 15), (3, 14, 15), (6, 42, 43), (7, 42, 43)],
    'east': [(1, 18, 19), (2, 38, 39), (3, 10, 11), (6, 94, 95), (7, 94, 95)],
}


def _read(data):
    if struct.unpack_from('<III', data) != (0x46546c67, 2, len(data)):
        raise ValueError('invalid GLB header')
    size, kind = struct.unpack_from('<II', data, 12)
    if kind != 0x4e4f534a:
        raise ValueError('missing GLB JSON')
    doc = json.loads(data[20:20 + size])
    offset = 20 + size
    length, kind = struct.unpack_from('<II', data, offset)
    if kind != 0x004e4942 or offset + 8 + length != len(data):
        raise ValueError('unsupported GLB chunks')
    return doc, data[offset + 8:]


def _array(doc, blob, index):
    a = doc['accessors'][index]
    view = doc['bufferViews'][a['bufferView']]
    if 'sparse' in a or 'byteStride' in view or view['buffer'] != 0:
        raise ValueError('unsupported accessor layout')
    dtype = {5123: '<u2', 5125: '<u4', 5126: '<f4'}[a['componentType']]
    width = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
    return np.frombuffer(blob, dtype=dtype, count=a['count'] * width,
                         offset=view.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, width)


def _make(source_doc, source_blob, side):
    doc = copy.deepcopy(source_doc)
    blob = bytearray(source_blob)
    nodes, meshes = [], []
    for node_id, first, second in _SELECTION[side]:
        old_node = source_doc['nodes'][node_id]
        if any(k in old_node for k in ('matrix', 'translation', 'rotation', 'scale', 'skin')):
            raise ValueError('source node is not identity')
        mesh = source_doc['meshes'][old_node['mesh']]
        primitive = copy.deepcopy(mesh['primitives'][0])
        index = _array(source_doc, source_blob, primitive['indices']).reshape(-1, 3)
        selected = index[[first, second]]
        positions = _array(source_doc, source_blob, primitive['attributes']['POSITION'])
        tri = positions[selected]
        x = float(tri[0, 0, 0])
        sign = -1 if side == 'west' else 1
        if not np.all(tri[:, :, 0] == x) or sign * x < 26.9:
            raise ValueError('source terminal selection changed')
        normals = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        if not np.all(sign * normals[:, 0] > 0):
            raise ValueError('source terminal winding changed')
        # Compact every vertex attribute to selected corners; preserving the
        # source's unused vertices would give importers the whole-building AABB.
        unique, remapped = np.unique(selected.reshape(-1), return_inverse=True)
        for name, old_index in list(primitive['attributes'].items()):
            old_accessor = source_doc['accessors'][old_index]
            values = _array(source_doc, source_blob, old_index)[unique]
            blob.extend(b'\0' * (-len(blob) % 4))
            v = len(doc['bufferViews'])
            raw = values.tobytes()
            doc['bufferViews'].append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(raw), 'target': 34962})
            blob.extend(raw)
            a = {k: copy.deepcopy(old_accessor[k]) for k in ('componentType', 'type', 'normalized') if k in old_accessor}
            a.update(bufferView=v, count=len(values))
            if name == 'POSITION':
                a.update(min=values.min(axis=0).tolist(), max=values.max(axis=0).tolist())
            primitive['attributes'][name] = len(doc['accessors'])
            doc['accessors'].append(a)
        blob.extend(b'\0' * (-len(blob) % 4))
        payload = remapped.astype('<u4').tobytes()
        view_index = len(doc['bufferViews'])
        doc['bufferViews'].append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(payload), 'target': 34963})
        blob.extend(payload)
        accessor_index = len(doc['accessors'])
        doc['accessors'].append({'bufferView': view_index, 'componentType': 5125, 'count': 6, 'type': 'SCALAR'})
        primitive['indices'] = accessor_index
        meshes.append({'name': 'cap_' + side + '_' + old_node.get('name', str(node_id)), 'primitives': [primitive]})
        # The section's horizontal slabs end at the cut plane, not at the old
        # whole-building overhang. Close that actual plane without reflection.
        target_x = 0.0
        nodes.append({'name': meshes[-1]['name'], 'mesh': len(meshes)-1,
                      'translation': [target_x - x, 0, 0]})
    doc['meshes'] = meshes
    doc['nodes'] = nodes
    doc['scenes'] = [{'name': side + '_external_cap', 'nodes': list(range(len(nodes)))}]
    doc['scene'] = 0
    # Animation/skin/node-indexed extensions are not part of the source contract.
    for key in ('animations', 'skins', 'cameras'):
        doc.pop(key, None)
    doc['buffers'][0]['byteLength'] = len(blob)
    text = json.dumps(doc, separators=(',', ':'), allow_nan=False).encode('utf8')
    text += b' ' * (-len(text) % 4)
    blob.extend(b'\0' * (-len(blob) % 4))
    return (struct.pack('<III', 0x46546c67, 2, 28 + len(text) + len(blob)) +
            struct.pack('<II', len(text), 0x4e4f534a) + text +
            struct.pack('<II', len(blob), 0x004e4942) + blob)


def export_caps(source, output_dir):
    """Write two new GLBs into an existing directory, refusing overwrite.

    Source must match the frozen source hash. Return west/east absolute Paths.
    These face-only, non-watertight closures are not structural or collision caps.
    """
    source, output_dir = Path(source), Path(output_dir)
    data = source.read_bytes()
    if hashlib.sha256(data).hexdigest() != SOURCE_SHA256:
        raise ValueError('unexpected source hash')
    if not output_dir.is_dir():
        raise ValueError('output_dir must exist')
    paths = {side: output_dir / ('section01_cap_' + side + '.glb') for side in _SELECTION}
    if any(p.exists() for p in paths.values()):
        raise FileExistsError('cap output already exists')
    doc, blob = _read(data)
    results = {side: _make(doc, blob, side) for side in paths}
    for side, path in paths.items():
        with path.open('xb') as f:
            f.write(results[side])
    return {side: path.resolve() for side, path in paths.items()}
