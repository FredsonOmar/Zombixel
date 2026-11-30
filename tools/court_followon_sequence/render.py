"""Render the explicit frozen GLB, checkpointing each inspected view."""
from pathlib import Path
import sys,json,hashlib

def main():
    import bpy
    from mathutils import Vector
    args=sys.argv[sys.argv.index('--')+1:];model=Path(args[0]);out=Path(args[1]);asset=args[2];out.mkdir(parents=True,exist_ok=True)
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False);bpy.ops.import_scene.gltf(filepath=str(model));bpy.context.view_layer.update()
    objects=[o for o in bpy.context.scene.objects if o.type=='MESH'];points=[o.matrix_world@Vector(v) for o in objects for v in o.bound_box];lo=Vector([min(p[i] for p in points) for i in range(3)]);hi=Vector([max(p[i] for p in points) for i in range(3)]);center=(lo+hi)/2;span=max(hi-lo)
    sc=bpy.context.scene;sc.render.engine='BLENDER_EEVEE';sc.eevee.taa_render_samples=32;sc.render.resolution_x=1100;sc.render.resolution_y=850;sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG';sc.world=bpy.data.worlds.new('Inspection environment');sc.world.color=(.3,.3,.3)
    bpy.ops.mesh.primitive_plane_add(size=span*8,location=(center.x,center.y,lo.z-.04));floor=bpy.context.object;floor.name='Inspection backdrop not in delivered asset';mat=bpy.data.materials.new('Backdrop');mat.diffuse_color=(.36,.36,.36,1);floor.data.materials.append(mat)
    for direction,power,size in [((1,-2,3),55,2),((-2,-.5,2),28,2),((0,2,3),40,1.5)]:
        d=bpy.data.lights.new('Inspection area','AREA');d.energy=power*span*span;d.shape='DISK';d.size=span*size;o=bpy.data.objects.new('Inspection light',d);sc.collection.objects.link(o);o.location=center+Vector(direction)*span;o.rotation_euler=(center-o.location).to_track_quat('-Z','Y').to_euler()
    d=bpy.data.cameras.new('Camera');cam=bpy.data.objects.new('Camera',d);sc.collection.objects.link(cam);sc.camera=cam;d.type='ORTHO';records=[]
    views=[('overview',(1,-1.5,1.2)),('opposite',(-1,1.5,1.2)),('elevated',(.02,-.05,2.5)),('detail',(1,-1.3,1.6))]
    for name,direction in views:
        target=center.copy();viewpoints=points
        if name=='detail':
            if asset=='open_vehicle_wash_bay':target=Vector((0,0,0));viewpoints=[target+Vector((x,y,z)) for x in (-.7,.7) for y in (-1.1,1.1) for z in (-.35,.3)]
            elif asset=='ground_satellite_dish':
                chosen=[o for o in objects if o.name.startswith(('Dish','Feed'))];viewpoints=[o.matrix_world@Vector(v) for o in chosen for v in o.bound_box];target=sum(viewpoints,Vector())/len(viewpoints);direction=(1,-1.7,1.1)
            elif asset=='rural_cattle_grid':target=Vector((0,0,0));viewpoints=[target+Vector((x,y,z)) for x in (-1.4,1.4) for y in (-1,1) for z in (-.6,.5)]
        v=Vector(direction).normalized();cam.location=target+v*span*3;cam.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler();rot=cam.rotation_euler.to_quaternion().inverted();projection=[rot@(p-target) for p in viewpoints];aspect=sc.render.resolution_x/sc.render.resolution_y;d.ortho_scale=max(2*max(abs(p.x) for p in projection),2*max(abs(p.y) for p in projection)*aspect)*1.12
        image=out/(name+'.png');sc.render.filepath=str(image);result=bpy.ops.render.render(write_still=True);assert 'FINISHED' in result and image.is_file()
        records.append({'view':name,'path':str(image),'sha256':sha(image),'camera':list(cam.location),'target':list(target),'ortho_scale':d.ortho_scale})
        report={'asset_id':asset,'model':str(model),'model_sha256':sha(model),'script_sha256':sha(Path(__file__)),'renderer':'Mixar EEVEE reimported explicit GLB','images':records}
        (out/'render-manifest.json').write_text(json.dumps(report,indent=2),encoding='utf8')

if __name__=='__main__':main()
