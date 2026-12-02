"""Render the asymmetric L through the existing corner and base renderers.

Run inside Mixar with CORNER_CONDITION and CORNER_VIEWS set. Limit each
invocation to at most two views; run each batch with an external 300 s timeout.
"""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'output/soviet-housing-corner-asymmetric'
CLAIM = OUT / 'production-claim.json'
OWNER = 'soviet-housing-conversation-corner-asymmetric'
VIEWS = ('frente', 'traseira', 'cobertura', 'cobertura_detalhe')
condition = os.environ.get('CORNER_CONDITION', '')
views = os.environ.get('CORNER_VIEWS', 'frente,cobertura').split(',')
if condition not in ('conservado', 'envelhecido'):
    raise ValueError('Set CORNER_CONDITION to conservado or envelhecido')
if not views or len(views) > 2 or len(set(views)) != len(views) or any(v not in VIEWS for v in views):
    raise ValueError('CORNER_VIEWS must contain one or two distinct known views')
if json.loads(CLAIM.read_text(encoding='utf-8')).get('owner') != OWNER:
    raise RuntimeError('Production claim missing or owned by another task')
model = ROOT / 'assets/environment_3d/soviet_housing' / ('bloco_baixo_esquina_l_assimetrico_' + condition + '.glb')
if not model.is_file():
    raise FileNotFoundError(model)
# The base renderer calls mkdir on import; do not create its shared directory.
if not (ROOT / 'output/soviet-housing-low').is_dir():
    raise RuntimeError('Shared renderer output directory does not exist; refusing to create it')

import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

real_spec = importlib.util.spec_from_file_location
base_path = (ROOT / 'ferramentas/soviet_housing/render.py').resolve()

class LoaderAdapter:
    def __init__(self, loader):
        self.loader = loader
    def create_module(self, spec):
        return self.loader.create_module(spec)
    def exec_module(self, module):
        self.loader.exec_module(module)
        base_aim = module.aim
        base_render = module.render_variant
        def adapted_render(_variant, **kwargs):
            # corner_l installs its own aim before this call. Keep its batching,
            # manifest merging and checks, but use a fixed 42x18 camera rig.
            module.OUT = OUT
            # Verify prior records before overwriting selected images. Remove
            # those records first so a failed batch leaves an honest partial
            # manifest, and corner_l can merge rerenders without stale hashes.
            manifest = OUT / ('render-' + condition + '.json')
            if manifest.exists():
                previous = json.loads(manifest.read_text(encoding='utf-8'))
                if previous.get('model_sha256') == hashlib.sha256(model.read_bytes()).hexdigest():
                    for row in previous['renders']:
                        if hashlib.sha256(Path(row['path']).read_bytes()).hexdigest() != row['sha256']:
                            raise RuntimeError('Previous image changed: ' + row['path'])
                    previous['renders'] = [row for row in previous['renders'] if row['view'] not in views]
                    manifest.write_text(json.dumps(previous, indent=2), encoding='utf-8')
            records = []
            ordered = [v for v in VIEWS if v in views]
            def asymmetric_aim(obj, target):
                if obj.type != 'CAMERA':
                    return base_aim(obj, target)
                name = ordered[len(records)]
                target = Vector((9, -9, 15)) if name == 'cobertura_detalhe' else Vector((20, -9, 8))
                direction = {'frente': (1, -1, .35), 'traseira': (-1, 1, .4),
                             'cobertura': (1, -1, 1.1), 'cobertura_detalhe': (1, -1, 1.1)}[name]
                # Elevated view needs more distance for the wide frame; keep
                # the rig identical between the two condition variants.
                distance = 30 if name == 'cobertura_detalhe' else (150 if name == 'cobertura' else 110)
                obj.location = target + Vector(direction).normalized() * distance
                base_aim(obj, target)
                bpy.context.view_layer.update()
                points = [ob.matrix_world @ Vector(corner) for ob in bpy.context.scene.objects
                          if ob.type == 'MESH' and not ob.name.startswith('Plane') for corner in ob.bound_box]
                projected = [world_to_camera_view(bpy.context.scene, obj, p) for p in points]
                fits = bool(projected) and all(.04 <= p.x <= .96 and .04 <= p.y <= .96 and p.z > 0 for p in projected)
                if name != 'cobertura_detalhe' and not fits:
                    raise RuntimeError('Fixed comparison camera does not frame the entire model: ' + name)
                records.append({'view': name, 'camera_xyz': list(obj.location), 'target_xyz': list(target),
                                'whole_model_in_frame': fits if name != 'cobertura_detalhe' else None})
            module.aim = asymmetric_aim
            result = base_render('esquina_l_assimetrico_' + condition, **kwargs)
            if len(result['renders']) != len(records):
                raise RuntimeError('Camera/render count mismatch')
            for row, record in zip(result['renders'], records):
                if row['view'] != record['view']:
                    raise RuntimeError('Camera/render label mismatch')
                row.update(record)
            return result
        module.render_variant = adapted_render

def adapter_spec(name, location, *args, **kwargs):
    spec = real_spec(name, location, *args, **kwargs)
    if Path(location).resolve() == base_path:
        spec.loader = LoaderAdapter(spec.loader)
    return spec

os.environ['CORNER_VIEWS'] = ','.join(views)
importlib.util.spec_from_file_location = adapter_spec
try:
    runpy.run_path(str(ROOT / 'ferramentas/soviet_housing/corner_l/render.py'), run_name='corner_asymmetric_adapter')
finally:
    importlib.util.spec_from_file_location = real_spec
