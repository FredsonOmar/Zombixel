"""Offline inspection of the exact final GLB with native path-traced lighting.
Ground and sky are presentation only; no substituted building geometry/materials.
"""
from pathlib import Path
import argparse,hashlib,json,math,sys
ROOT=Path('C:/Projects/jogo godot 2');OUT=ROOT/'output/commercial-office-tower/revision-04'
def main():
    import bpy
    from mathutils import Vector
    p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=Path(a.out).resolve();out.relative_to(OUT)
    if out.exists():raise FileExistsError(out)
    model=OUT/'candidate-b/edificio_comercial_realismo.glb';digest=hashlib.sha256(model.read_bytes()).hexdigest()
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False);bpy.ops.import_scene.gltf(filepath=str(model))
    out.mkdir()
    world=bpy.context.scene.world or bpy.data.worlds.new('Inspection sky');bpy.context.scene.world=world;world.use_nodes=True
    nodes=world.node_tree.nodes;nodes.clear();output=nodes.new('ShaderNodeOutputWorld');background=nodes.new('ShaderNodeBackground');sky=nodes.new('ShaderNodeTexSky');sky.sky_type='HOSEK_WILKIE';sky.sun_direction=Vector((-.4,-.5,.65)).normalized();sky.turbidity=2.3;sky.ground_albedo=.18;background.inputs['Strength'].default_value=.25;world.node_tree.links.new(sky.outputs['Color'],background.inputs['Color']);world.node_tree.links.new(background.outputs['Background'],output.inputs['Surface'])
    bpy.ops.object.light_add(type='SUN');sun=bpy.context.object;sun.rotation_euler=Vector((.4,.5,-.65)).to_track_quat('-Z','Y').to_euler();sun.data.energy=2.3;sun.data.angle=math.radians(2)
    background.inputs['Strength'].default_value=1.2
    bpy.ops.object.light_add(type='AREA',location=(30,-45,44));fill=bpy.context.object;fill.rotation_euler=(Vector((0,0,20))-fill.location).to_track_quat('-Z','Y').to_euler();fill.data.energy=25000;fill.data.shape='DISK';fill.data.size=55
    bpy.ops.mesh.primitive_plane_add(size=500,location=(0,0,-.91));ground=bpy.context.object;ground.name='Presentation ground (not asset)';mat=bpy.data.materials.new('Presentation ground');mat.use_nodes=True;bs=mat.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(.16,.17,.17,1);bs.inputs['Roughness'].default_value=.92;ground.data.materials.append(mat)
    bpy.ops.object.camera_add();camera=bpy.context.object;bpy.context.scene.camera=camera;camera.data.lens=55;camera.data.clip_start=.05;camera.data.clip_end=1000
    scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=40;scene.cycles.use_denoising=True;scene.cycles.max_bounces=8;scene.cycles.transparent_max_bounces=12;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='AgX';scene.view_settings.exposure=.6
    records=[]
    for name,pos,target,res in [('material-pathtraced',(6.9,-19.7,18.6),(3.0,-12.4,17.4),(1152,1000)),('overview-pathtraced',(63,-80,43),(0,0,20),(1000,1152))]:
        camera.location=pos;camera.rotation_euler=(Vector(target)-camera.location).to_track_quat('-Z','Y').to_euler();scene.render.resolution_x=res[0];scene.render.resolution_y=res[1];scene.render.filepath=str(out/(name+'.png'));bpy.ops.render.render(write_still=True)
        path=out/(name+'.png');records.append({'name':name,'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'camera':pos,'target':target,'resolution':res})
    (out/'renders.json').write_text(json.dumps({'model':str(model),'sha256':digest,'renderer':'Mixar Cycles, 40 samples AgX, Hosek-Wilkie sky plus sun; ground presentation only','geometry_material_overrides':False,'views':records},indent=2),encoding='utf8');print('RENDERS',json.dumps(records))
if __name__=='__main__':main()
