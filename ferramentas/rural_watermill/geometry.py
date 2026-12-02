"""Read-only sampled audit of imported, world-transformed GLB triangles (Z up).

Mixar: mixar.exe -b --factory-startup --python-exit-code 5 --python
  geometry.py -- INPUT.glb [REPORT.json]
This is not a structural, collision, rendering, or continuous-coverage proof.
"""
import hashlib
import importlib.util
import json
import math
import os
import re
import sys

_spec = importlib.util.spec_from_file_location('lookout_geometry', os.path.join(os.path.dirname(__file__), '..', 'forest_lookout_tower', 'geometry.py'))
_ref = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_ref)
bounds, contact, aperture = _ref.bounds, _ref.contact, _ref.aperture
TOL = .005


def normalized(name):
    value = name.lower().replace('-', '_')
    base = re.sub(r'\.\d{3}$', '', value)
    required = {'axle', 'bearing_inner', 'bearing_outer', 'trough_bottom', 'roof_left', 'roof_right', 'wall_front_left', 'wall_front_right', 'wall_front_windowbottom', 'wall_front_windowtop', 'window_glass'}
    return base if base in required or re.fullmatch(r'wheel_(rim|spoke|blade)_.+', base) else value


def multi_contact(a, b):
    # Unlike a surface-to-surface gap this accepts intentional solid overlaps.
    spec = importlib.util.spec_from_file_location('watermill_support', os.path.join(os.path.dirname(__file__), 'support_checks.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    result = module.pair_contact(a, b, TOL)
    return {**result, 'method': '25 projected triangle ray intervals per axis; >=3 overlap or gap <=0.005m; assumes simple closed solids'}


def audit(meshes):
    mapped, checks = {}, []
    for name, tris in meshes.items():
        key = normalized(name)
        if key in mapped:
            checks.append({'check': 'duplicate_label', 'label': key, 'pass': False})
        else:
            mapped[key] = tris
    def require(name):
        tris = mapped.get(name, [])
        if not tris:
            checks.append({'check': 'required_label', 'label': name, 'pass': False})
        return tris
    def pair(label, a, b):
        aa, bb = require(a), require(b)
        if aa and bb:
            checks.append({'check': label, 'parts': [a, b], **multi_contact(aa, bb)})
    axle = require('axle')
    for name in ('bearing_inner', 'bearing_outer'):
        pair('axle_bearing_contact', 'axle', name)
    for side in ('left', 'right'):
        for part in ('rim', 'spoke'):
            pattern = re.compile(r'^wheel_' + part + '_' + side + r'_(\d+)$')
            names = sorted(n for n in mapped if pattern.fullmatch(n) and mapped[n])
            checks.append({'check': 'wheel_component_count', 'label': part+'_'+side,
                           'count': len(names), 'minimum': 3, 'pass': len(names) >= 3})
    blades = sorted(n for n in mapped if re.fullmatch(r'wheel_blade_\d+', n) and mapped[n])
    checks.append({'check': 'wheel_component_count', 'label': 'blades', 'count': len(blades), 'minimum': 3, 'pass': len(blades) >= 3})
    trough = require('trough_bottom')
    rims = [t for n, ts in mapped.items() if re.fullmatch(r'wheel_rim_(left|right)_\d+', n) for t in ts]
    if trough and rims:
        tb, rb = bounds(trough), bounds(rims)
        checks.append({'check': 'trough_above_wheel', 'pass': tb[2][0] >= rb[2][1] - TOL,
                       'trough_bottom_z': tb[2][0], 'wheel_top_z': rb[2][1],
                       'note': 'AABB elevation only; does not establish trough support or flow alignment.'})
    pair('roof_ridge_contact', 'roof_left', 'roof_right')
    walls = []
    for name in ('wall_front_left', 'wall_front_right', 'wall_front_windowbottom', 'wall_front_windowtop'):
        walls.extend(require(name))
    glass = require('window_glass')
    if glass and walls:
        checks.append({'check': 'window_aperture', **aperture(glass, walls)})
    return {'pass': bool(checks) and all(c['pass'] for c in checks), 'checks': checks,
            'limitations': 'Finite triangle-ray samples and 0.005 m contact tolerance; Z-up after import. Counts do not prove circularity, blade attachments, wheel gaps, bearing support, trough support, watertightness or physical integrity; see supplementary wheel and support reports. Window test checks only four named front wall parts. No engine, appearance or animation validation.'}


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    if len(args) not in (1, 2):
        raise SystemExit('Usage: geometry.py -- INPUT.glb [REPORT.json]')
    import bpy
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(args[0]))
    graph = bpy.context.evaluated_depsgraph_get(); meshes = {}
    for ob in bpy.context.scene.objects:
        if ob.type != 'MESH':
            continue
        obj = ob.evaluated_get(graph); mesh = obj.to_mesh()
        try:
            mesh.calc_loop_triangles(); matrix = obj.matrix_world
            tris = [tuple(tuple(matrix @ mesh.vertices[i].co) for i in t.vertices) for t in mesh.loop_triangles]
            if not all(math.isfinite(x) for t in tris for p in t for x in p):
                raise ValueError('non-finite geometry: '+ob.name)
            meshes[ob.name] = tris
        finally:
            obj.to_mesh_clear()
    report = audit(meshes)
    with open(args[0], 'rb') as f:
        report['input_sha256'] = hashlib.sha256(f.read()).hexdigest()
    report['input'] = os.path.abspath(args[0]); report['mesh_labels'] = sorted(meshes)
    text = json.dumps(report, indent=2, allow_nan=False); print(text)
    if len(args) == 2:
        with open(args[1], 'w', encoding='utf-8') as f:
            f.write(text+'\n')
    if not report['pass']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
