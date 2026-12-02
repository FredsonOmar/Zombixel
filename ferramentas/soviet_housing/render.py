"""Reimport exported GLBs and render daylight inspection views in Mixar."""
import bpy
import math
import os
import json
import hashlib
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'output/soviet-housing-low'
OUT.mkdir(parents=True, exist_ok=True)


def aim(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat('-Z', 'Y').to_euler()


def render_variant(variant,roof_detail_target=None,comparison_width=None):
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    path = ROOT / 'assets/environment_3d/soviet_housing' / ('bloco_baixo_' + variant + '.glb')
    source_hash=hashlib.sha256(path.read_bytes()).hexdigest()
    rendered=[]
    bpy.ops.import_scene.gltf(filepath=str(path))
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == 'MESH']
    if not meshes:
        raise RuntimeError('Imported GLB has no meshes: ' + str(path))
    bpy.context.view_layer.update()
    points = [obj.matrix_world @ Vector(corner) for obj in meshes for corner in obj.bound_box]
    lo = Vector(tuple(min(p[i] for p in points) for i in range(3)))
    hi = Vector(tuple(max(p[i] for p in points) for i in range(3)))
    center = (lo + hi) / 2
    width, depth, height = hi - lo
    if min(width, depth, height) <= 0:
        raise RuntimeError('Invalid imported bounds: ' + str(path))

    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 820
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes.get('Background')
    sky=scene.world.node_tree.nodes.new('ShaderNodeTexSky')
    sky_types={item.identifier for item in sky.bl_rna.properties['sky_type'].enum_items}
    sky.sky_type='NISHITA' if 'NISHITA' in sky_types else 'MULTIPLE_SCATTERING'
    sky.sun_elevation=math.radians(33);sky.sun_rotation=math.radians(125)
    sky.sun_disc=False
    scene.world.node_tree.links.new(sky.outputs['Color'],background.inputs['Color'])
    background.inputs['Strength'].default_value = .10
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.exposure=-.35
    sun_data = bpy.data.lights.new('Daylight', 'SUN')
    sun_data.energy = 3.5
    sun_data.angle = 0.025
    sun = bpy.data.objects.new('Daylight', sun_data)
    scene.collection.objects.link(sun)
    sun.location = center + Vector((-width * .4, -width * .6, width))
    aim(sun, center)

    bpy.ops.mesh.primitive_plane_add(size=max(width, depth) * 8, location=(center.x, center.y, lo.z - .03))
    ground = bpy.context.object
    material = bpy.data.materials.new('inspection_ground')
    material.use_nodes=True
    shader=material.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=(.13,.125,.11,1)
    shader.inputs['Roughness'].default_value=.96
    noise=material.node_tree.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=8
    bump=material.node_tree.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.22;bump.inputs['Distance'].default_value=.02
    material.node_tree.links.new(noise.outputs['Fac'],bump.inputs['Height'])
    material.node_tree.links.new(bump.outputs['Normal'],shader.inputs['Normal'])
    ground.data.materials.append(material)

    camera_data = bpy.data.cameras.new('Inspection')
    camera = bpy.data.objects.new('Inspection', camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera_data.type = 'PERSP'
    camera_data.lens=48
    overview_scale = max((comparison_width if comparison_width is not None else width) * 1.28, (height + depth * .35) * 1600 / 820 * 1.2)
    distance = max(width, depth, height)
    for label, direction, scale in (
        ('frente', Vector((-.33, -1, .08)), overview_scale),
        ('traseira', Vector((.33, 1, .08)), overview_scale),
        ('detalhe', Vector((-.65, -1, .10)), max(height * 1.12, width * .34)),
        ('material', Vector((-.65,-1,.10)), 7.5),
        ('cobertura',Vector((-.35,-1,.90)),overview_scale),
        ('cobertura_detalhe',Vector((-.50,-1,1.10)),22.0),
    ):
        selected_views={v for v in os.environ.get('HOUSING_VIEWS','').split(',') if v}
        if selected_views and label not in selected_views:
            continue
        if os.environ.get('HOUSING_ROOF_ONLY') and (variant!='envelhecido' or not label.startswith('cobertura')):
            continue
        if os.environ.get('HOUSING_MATERIAL_DETAIL_ONLY') and (variant!='envelhecido' or label!='material'):
            continue
        if os.environ.get('HOUSING_PREVIEW_ONLY') and (variant!='envelhecido' or label not in ('frente','detalhe')):
            continue
        target=center.copy()
        if label=='detalhe':target.y=lo.y-.8
        if label=='material':target=Vector((1.5,-4.8,6.8))
        if label=='cobertura_detalhe':target=Vector(roof_detail_target if roof_detail_target is not None else (7.5,0,14.9))
        camera.location = target + direction.normalized() * scale * 1.45
        aim(camera, target)
        camera_data.ortho_scale = scale
        scene.render.filepath = str(OUT / (variant + '_' + label + '.png'))
        output=Path(scene.render.filepath)
        before_mtime=output.stat().st_mtime_ns if output.exists() else 0
        result = bpy.ops.render.render(write_still=True)
        print('RENDER RESULT', result, scene.render.filepath, flush=True)
        if 'FINISHED' not in result or not Path(scene.render.filepath).is_file():
            raise RuntimeError('Render failed: ' + scene.render.filepath)
        if output.stat().st_mtime_ns<=before_mtime:
            raise RuntimeError('Expected a fresh render: '+str(output))
        rendered.append({'view':label,'path':str(output),'sha256':hashlib.sha256(output.read_bytes()).hexdigest(),'camera_xyz':list(camera.location),'target_xyz':list(target)})
    if hashlib.sha256(path.read_bytes()).hexdigest()!=source_hash:
        raise RuntimeError('GLB changed during render: '+str(path))
    return {'variant':variant,'model':str(path),'model_sha256':source_hash,'renders':rendered}


if __name__=='__main__':
    selected_variant=os.environ.get('HOUSING_VARIANT')
    if selected_variant and selected_variant not in ('conservado','envelhecido'):
        raise ValueError('Unknown HOUSING_VARIANT: '+selected_variant)
    records=[render_variant(variant) for variant in ((selected_variant,) if selected_variant else ('conservado','envelhecido'))]
    (OUT/'render-manifest.json').write_text(json.dumps(records,indent=2),encoding='utf-8')
