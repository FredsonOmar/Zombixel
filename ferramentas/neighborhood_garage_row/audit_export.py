"""Read-only GLB audit; prints JSON, never edits the model or creates reports.

Run: python -B ferramentas/neighborhood_garage_row/audit_export.py [model.glb]
Combines the project's independent GLB and UV-derivative tangent validators.
World bounds are measured from actual vertices in the active scene. Geometry
inventory cannot establish closed doors, support contact, or artistic quality.
"""
import argparse
import hashlib
import importlib.util
import io
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT / 'assets/environment_3d/neighborhood_garage_row/garagens_bairro.glb'


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def local_matrix(node):
    if 'matrix' in node:
        return np.array(node['matrix'], dtype=float).reshape((4, 4), order='F')
    x, y, z, w = node.get('rotation', [0, 0, 0, 1])
    norm = math.sqrt(x*x+y*y+z*z+w*w)
    if not math.isfinite(norm) or abs(norm-1) > .001:
        raise ValueError('invalid node rotation quaternion')
    rotation = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w), 0],
                         [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w), 0],
                         [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y), 0],
                         [0, 0, 0, 1]], dtype=float)
    matrix = rotation @ np.diag([*node.get('scale', [1, 1, 1]), 1])
    matrix[:3, 3] = node.get('translation', [0, 0, 0])
    return matrix


def scene_geometry(a):
    doc = a.doc
    nodes = doc.get('nodes', [])
    scenes = doc.get('scenes', [])
    if not scenes:
        raise ValueError('no scenes')
    scene_index = doc.get('scene', 0)
    roots = scenes[scene_index].get('nodes', [])
    records, seen = [], set()

    def visit(index, parent):
        if not isinstance(index, int) or index < 0 or index >= len(nodes) or index in seen:
            raise ValueError('invalid, cyclic or multiply parented scene node: ' + str(index))
        seen.add(index)
        node = nodes[index]
        matrix = parent @ local_matrix(node)
        if not np.isfinite(matrix).all():
            raise ValueError('non-finite node transform')
        if 'mesh' in node:
            mesh = doc['meshes'][node['mesh']]
            positions = []
            for primitive in mesh.get('primitives', []):
                v = np.asarray(a.accessor(primitive['attributes']['POSITION'])[1], dtype=float)
                positions.append(v @ matrix[:3, :3].T + matrix[:3, 3])
            if positions:
                p = np.concatenate(positions)
                records.append({'node': index, 'name': node.get('name', ''), 'mesh': node['mesh'],
                                'min': p.min(axis=0).tolist(), 'max': p.max(axis=0).tolist(),
                                'vertices': len(p)})
        for child in node.get('children', []):
            visit(child, matrix)
    for root in roots:
        visit(root, np.eye(4))
    if not records:
        raise ValueError('active scene has no mesh vertices')
    lo = np.min([r['min'] for r in records], axis=0)
    hi = np.max([r['max'] for r in records], axis=0)
    return {'scene': scene_index, 'mesh_instances': len(records), 'bounds_min': lo.tolist(),
            'bounds_max': hi.tolist(), 'dimensions': (hi-lo).tolist(), 'nodes': records}


def material_alpha(a):
    result, errors = [], []
    for i, mat in enumerate(a.doc.get('materials', [])):
        label = f'material {i}'
        mode = mat.get('alphaMode', 'OPAQUE')
        pbr = mat.get('pbrMetallicRoughness', {})
        factor = pbr.get('baseColorFactor', [1, 1, 1, 1])
        try:
            if mode not in ('OPAQUE', 'MASK', 'BLEND'):
                raise ValueError('invalid alphaMode')
            if len(factor) != 4 or any(not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(v) or not 0 <= v <= 1 for v in factor):
                raise ValueError('invalid baseColorFactor')
            cutoff = mat.get('alphaCutoff', .5)
            if not isinstance(cutoff, (int, float)) or isinstance(cutoff, bool) or not math.isfinite(cutoff) or cutoff < 0:
                raise ValueError('invalid alphaCutoff')
            row = {'index': i, 'name': mat.get('name', ''), 'mode': mode,
                   'factor_alpha': factor[3], 'cutoff': cutoff if mode == 'MASK' else None,
                   'texture_alpha_range': None}
            if 'baseColorTexture' in pbr:
                tex = a.doc['textures'][pbr['baseColorTexture']['index']]
                image = a.doc['images'][tex['source']]
                data = a.read_uri(image['uri']) if 'uri' in image else a.view(image['bufferView'])[0]
                with Image.open(io.BytesIO(data)) as im:
                    im.load()
                    row['texture_alpha_range'] = list(im.convert('RGBA').getchannel('A').getextrema())
                row['texcoord'] = pbr['baseColorTexture'].get('texCoord', 0)
            result.append(row)
        except (KeyError, IndexError, TypeError, ValueError, OSError) as exc:
            errors.append(label + ': ' + str(exc))
    return {'materials': result, 'errors': errors}


def audit(path):
    path = Path(path)
    validator = load('garage_validator', ROOT/'ferramentas/fuel_station/validate.py')
    tangent = load('garage_tangent', ROOT/'ferramentas/structure_completion_batch/tangent_check.py')
    a = validator.Audit(path)
    result = a.run()
    report = {'path': str(path), 'sha256': None, 'glb': result, 'tangent': None,
              'scene_geometry': None, 'alpha': None, 'additional_errors': [],
              'limitations': ['Not a full Khronos schema/extension validator.',
                'World bounds use active-scene vertex positions, not deformation or collision.',
                'Alpha reports factors and texture ranges, not rendered transparency.',
                'Three doors, support/junctions, determinism, render, viewer and Godot are not established.']}
    if path.is_file():
        report['sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
    if not result['errors']:
        report['tangent'] = tangent.audit_tangent_basis(a)
        try:
            report['scene_geometry'] = scene_geometry(a)
            report['alpha'] = material_alpha(a)
            report['additional_errors'].extend(report['alpha']['errors'])
        except (KeyError, IndexError, TypeError, ValueError, OverflowError) as exc:
            report['additional_errors'].append('scene geometry/material audit: ' + str(exc))
    report['passed'] = bool(not result['errors'] and not result['warnings'] and report['tangent']
                            and report['tangent']['passed'] and not report['additional_errors'])
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model', nargs='?', type=Path, default=MODEL)
    args = parser.parse_args()
    report = audit(args.model)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
