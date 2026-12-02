#!/usr/bin/env python3
"""Offline GLB audit; requires the project hospital_laboratory helper and Pillow.

Does not import the model into an engine. Exit status is nonzero on errors.
"""
import argparse
import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT / 'assets/environment_3d/roadside_return_point/ponto_retorno.glb'
REPORT = ROOT / 'output/roadside-return-point/audit.json'
# This helper is guarded by __main__; never import the workshop build script.
spec = importlib.util.spec_from_file_location('hospital_glb_audit', ROOT / 'ferramentas/hospital_laboratory/audit.py')
helper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helper)


class RoadAudit(helper.Audit):
    def run(self):
        super().run()
        self.result['limitations'].extend([
            'World bounds are static scene node transforms and mesh vertices, not evaluated skins, morph targets or animations.',
            'Tangent comparison uses TEXCOORD_0, triangle derivatives and per-vertex interpolated bases; seams and smoothing can produce discrepancies.',
            'No full glTF specification conformance, native engine import or rendered visual evidence.'
        ])
        self.basis_checks()
        self.world_geometry()
        self.result['status'] = 'FAIL' if self.errors else 'WARN' if self.warnings else 'PASS'
        return self.result

    def basis_checks(self):
        for item in self.result['primitives']:
            mi, pi = item['mesh'], item['primitive']
            p = self.doc['meshes'][mi]['primitives'][pi]
            attrs = p.get('attributes', {})
            if not all(x in attrs for x in ('POSITION', 'NORMAL', 'TANGENT', 'TEXCOORD_0')):
                item['tangent_basis'] = {'status': 'not_checked', 'reason': 'required attributes missing'}
                continue
            try:
                pos, norm, tang, uv = [np.asarray(self.accessor(attrs[x])[1], dtype=float) for x in ('POSITION', 'NORMAL', 'TANGENT', 'TEXCOORD_0')]
                if pos.ndim != 2 or pos.shape[1] != 3 or norm.shape != pos.shape or tang.shape != (len(pos), 4) or uv.shape != (len(pos), 2):
                    raise ValueError('invalid attribute dimensions or counts')
                if not all(np.isfinite(x).all() for x in (pos, norm, tang, uv)):
                    raise ValueError('non-finite attributes')
                ids = [v[0] for v in self.accessor(p['indices'])[1]] if 'indices' in p else list(range(len(pos)))
                if any(i < 0 or i >= len(pos) for i in ids): raise ValueError('index out of range')
                mode = p.get('mode', 4)
                if mode == 4: tris = [ids[i:i+3] for i in range(0, len(ids)-2, 3)]
                elif mode == 5: tris = [ids[i:i+3] if i % 2 == 0 else [ids[i+1], ids[i], ids[i+2]] for i in range(len(ids)-2)]
                elif mode == 6: tris = [[ids[0], ids[i], ids[i+1]] for i in range(1, len(ids)-1)] if ids else []
                else:
                    item['tangent_basis'] = {'status': 'not_checked', 'reason': 'non-triangle primitive'}; continue
                orth = np.abs(np.einsum('ij,ij->i', norm, tang[:, :3]))
                checked = uvdeg = geomdeg = mismatch = direction = 0
                for a,b,c in tris:
                    e1, e2 = pos[b]-pos[a], pos[c]-pos[a]
                    if np.dot(np.cross(e1,e2), np.cross(e1,e2)) <= 1e-24:
                        geomdeg += 1; continue
                    d1, d2 = uv[b]-uv[a], uv[c]-uv[a]
                    det = d1[0]*d2[1]-d1[1]*d2[0]
                    if abs(det) <= 1e-12: uvdeg += 1; continue
                    t = (e1*d2[1]-e2*d1[1])/det
                    bt = (e2*d1[0]-e1*d2[0])/det
                    for i in (a,b,c):
                        projected = t - norm[i]*np.dot(norm[i], t)
                        length = np.linalg.norm(projected)
                        sign = np.dot(np.cross(norm[i], tang[i,:3]), bt)*tang[i,3]
                        if length <= 1e-15 or abs(sign) <= 1e-15: continue
                        checked += 1
                        if np.dot(projected/length, tang[i,:3]) < 0: direction += 1
                        if sign < 0: mismatch += 1
                result = {'status': 'checked', 'triangle_count': len(tris), 'geometric_degenerate_triangles_skipped': geomdeg,
                          'uv_degenerate_triangles': uvdeg, 'vertex_triangle_samples': checked,
                          'opposite_tangent_direction_samples': direction, 'handedness_mismatch_samples': mismatch,
                          'normal_tangent_nonorthogonal_vertices_over_0_02': int((orth > .02).sum()),
                          'uv_min': uv.min(axis=0).tolist() if len(uv) else None,
                          'uv_max': uv.max(axis=0).tolist() if len(uv) else None}
                item['tangent_basis'] = result
                if uvdeg or mismatch or direction or result['normal_tangent_nonorthogonal_vertices_over_0_02']:
                    self.warn(f'mesh {mi} primitive {pi}: tangent/UV basis discrepancies; see tangent_basis')
            except (ValueError, KeyError, IndexError, TypeError) as exc:
                item['tangent_basis'] = {'status': 'not_checked', 'reason': str(exc)}
                self.warn(f'mesh {mi} primitive {pi}: tangent basis not checked: {exc}')

    def world_geometry(self):
        nodes = self.doc.get('nodes', [])
        scenes = self.doc.get('scenes', [])
        evidence = {'coordinate_system': 'glTF Y-up, static world coordinates', 'instances': [], 'bounds': None}
        self.result['geometry_evidence'] = evidence
        if not scenes:
            self.warn('No scene: world bounds not measured'); return
        scene_index = self.doc.get('scene', 0)
        try:
            roots = scenes[scene_index].get('nodes', [])
            all_points = []
            def walk(i, parent, ancestors):
                if i in ancestors: raise ValueError('node cycle')
                node = nodes[i]
                if 'matrix' in node:
                    m = np.array(node['matrix'], dtype=float).reshape((4,4), order='F')
                else:
                    x,y,z,w = node.get('rotation', [0,0,0,1])
                    rot = np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w),0], [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w),0], [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y),0], [0,0,0,1]], dtype=float)
                    m = rot @ np.diag([*node.get('scale',[1,1,1]),1]); m[:3,3] = node.get('translation',[0,0,0])
                world = parent @ m
                if 'mesh' in node:
                    mesh = self.doc['meshes'][node['mesh']]; points = []
                    for primitive in mesh.get('primitives', []):
                        if 'POSITION' not in primitive.get('attributes', {}): continue
                        v = np.asarray(self.accessor(primitive['attributes']['POSITION'])[1], dtype=float)
                        if v.ndim != 2 or v.shape[1] != 3 or not np.isfinite(v).all(): raise ValueError('invalid positions')
                        if len(v): points.append((np.c_[v, np.ones(len(v))] @ world.T)[:,:3])
                    if points:
                        pts = np.concatenate(points); all_points.append(pts)
                        evidence['instances'].append({'node': i, 'name': node.get('name'), 'mesh': node['mesh'], 'mesh_name': mesh.get('name'), 'vertex_samples': len(pts), 'min': pts.min(axis=0).tolist(), 'max': pts.max(axis=0).tolist()})
                for child in node.get('children', []): walk(child, world, ancestors | {i})
            for root in roots: walk(root, np.eye(4), set())
            if all_points:
                pts = np.concatenate(all_points)
                evidence['bounds'] = {'min': pts.min(axis=0).tolist(), 'max': pts.max(axis=0).tolist(), 'extent': (pts.max(axis=0)-pts.min(axis=0)).tolist()}
            else: self.warn('Scene has no measurable mesh vertices')
        except (ValueError, KeyError, IndexError, TypeError, RecursionError) as exc:
            evidence['error'] = str(exc); self.error(f'world geometry: {exc}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('glb', nargs='?', type=Path, default=MODEL)
    parser.add_argument('--report', type=Path, default=REPORT)
    args = parser.parse_args()
    audit = RoadAudit(args.glb)
    try:
        report = audit.run()
    except Exception as exc:
        audit.error(f'Cannot complete audit: {type(exc).__name__}: {exc}')
        audit.result['status'] = 'FAIL'; report = audit.result
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False)+'\n', encoding='utf-8')
    print(f"{report['status']}: {args.glb} | {len(audit.errors)} errors, {len(audit.warnings)} warnings | {args.report}")
    return 1 if audit.errors or audit.warnings else 0

if __name__ == '__main__':
    sys.exit(main())
