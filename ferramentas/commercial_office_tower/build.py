"""Local commercial tower generator. Import has no scene side effects.
Run: mixar -b --factory-startup -t 4 --python-exit-code 5 --python build.py -- --out <fresh-dir>
Render reimported GLB: same command plus --render-only --out <existing-dir>.
"""
import os, sys, math, json, hashlib, struct, argparse
from pathlib import Path

ROOT = Path('C:/Projects/jogo godot 2')
REF = ROOT/'references/commercial_office_tower'
REFS = ['a168d5e2_Gemini_Generated_Image111.jpeg','37a0e60e_Gemini_Generated_Image112.jpeg','9d694b95_Gemini_Generated_Image113.jpeg','3b668d2e_Gemini_Generated_Image115.jpeg','50181a5d_Gemini_Generated_Image117.jpeg']

def args():
    p=argparse.ArgumentParser(); p.add_argument('--out',required=True); p.add_argument('--render-only',action='store_true')
    return p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])

def main():
    import bpy
    from mathutils import Vector
    a=args(); out=Path(a.out)
    if a.render_only:
        glb=out/'commercial_office_tower.glb'
        if not glb.is_file(): raise RuntimeError('GLB not found')
        bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
        bpy.ops.import_scene.gltf(filepath=str(glb))
        world=bpy.context.scene.world; world.color=(0.4,0.4,0.4)
        bpy.ops.object.light_add(type='AREA',location=(70,-100,145)); light=bpy.context.object; light.data.energy=2500; light.data.shape='DISK'; light.data.size=90
        bpy.ops.object.light_add(type='SUN',location=(0,0,100)); bpy.context.object.rotation_euler=(0.4,-0.55,-0.35); bpy.context.object.data.energy=2.4
        bpy.ops.object.camera_add(location=(120,-155,122)); cam=bpy.context.object; cam.rotation_euler=(Vector((0,0,55))-cam.location).to_track_quat('-Z','Y').to_euler(); cam.data.type='ORTHO'; cam.data.ortho_scale=145
        sc=bpy.context.scene; sc.camera=cam; sc.render.engine='CYCLES'; sc.cycles.samples=24; sc.render.resolution_x=900; sc.render.resolution_y=1100; sc.render.resolution_percentage=100; sc.render.image_settings.file_format='PNG'; sc.render.filepath=str(out/'reimport_exterior.png'); bpy.ops.render.render(write_still=True)
        print('REIMPORTED_RENDER',sc.render.filepath); return
    if out.exists(): raise RuntimeError('Refusing to overwrite output '+str(out))
    out.mkdir(parents=True)
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    mats={}
    for name,col,metal,rough in [('Concrete',(0.39,0.42,0.43,1),0,.8),('Dark_Frame',(0.075,0.10,0.12,1),.7,.32),('Glass_Cyan',(0.12,0.36,0.42,1),.45,.23),('Floor_Tile',(0.57,0.59,0.57,1),0,.72),('Partition',(0.62,0.65,0.63,1),0,.7),('Desk',(0.49,0.38,0.25,1),0,.58),('Monitor',(0.025,0.035,0.04,1),.15,.4),('Screen',(0.09,0.19,0.23,1),.2,.3),('Red_Door',(0.52,0.035,0.035,1),.25,.4),('Metal',(0.32,0.36,0.37,1),.8,.27),('White',(0.86,0.88,0.84,1),0,.65),('Roof',(0.19,0.21,0.21,1),0,.8),('Yellow',(0.95,0.69,0.13,1),0,.55)]:
        m=bpy.data.materials.new(name); m.diffuse_color=col; m.use_nodes=True; bs=m.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=col; bs.inputs['Metallic'].default_value=metal; bs.inputs['Roughness'].default_value=rough; mats[name]=m
    class Batch:
        def __init__(self): self.data={}
        def box(self,mat,x,y,z,sx,sy,sz):
            if min(sx,sy,sz)<=0: raise ValueError('invalid box')
            d=self.data.setdefault(mat,[[],[],[]]); v,f,uv=d; x0=x-sx/2;x1=x+sx/2;y0=y-sy/2;y1=y+sy/2;z0=z-sz/2;z1=z+sz/2
            faces=[[(x0,y0,z0),(x0,y1,z0),(x1,y1,z0),(x1,y0,z0)],[(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)],[(x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1)],[(x1,y0,z0),(x1,y1,z0),(x1,y1,z1),(x1,y0,z1)],[(x1,y1,z0),(x0,y1,z0),(x0,y1,z1),(x1,y1,z1)],[(x0,y1,z0),(x0,y0,z0),(x0,y0,z1),(x0,y1,z1)]]
            for quad in faces:
                idx=len(v);v.extend(quad);f.append((idx,idx+1,idx+2,idx+3));uv.extend([(0,0),(1,0),(1,1),(0,1)])
        def emit(self,prefix,collection):
            for mat,(v,f,uv) in self.data.items():
                mesh=bpy.data.meshes.new(prefix+'_'+mat); mesh.from_pydata(v,[],f); mesh.update(); lay=mesh.uv_layers.new(name='UVMap')
                for poly in mesh.polygons:
                    for li in poly.loop_indices: lay.data[li].uv=uv[li]
                ob=bpy.data.objects.new(prefix+'_'+mat,mesh);collection.objects.link(ob);ob.data.materials.append(mats[mat])
    def box(b,m,pos,size): b.box(m,*pos,*size)
    def slab(b,z):
        box(b,'Floor_Tile',(0,-3.5,z-.15),(24,17,.3));box(b,'Floor_Tile',(3,8.5,z-.15),(18,7,.3));box(b,'Floor_Tile',(-9,5.55,z-.15),(6,1.1,.3))
    def shell(b,h):
        # Curtain wall: rear stair/service boundaries remain solid; front doorway at ground is built separately.
        for side in (-1,1):
            box(b,'Glass_Cyan',(side*11.94,0,h/2),(.10,24,h))
            for yy in [-9,-6,-3,0,3,6,9]: box(b,'Dark_Frame',(side*12,yy,h/2),(.22,.18,h))
        for y in (-12,12):
            box(b,'Glass_Cyan',(0,y,h/2),(24,.10,h))
            for xx in [-9,-6,-3,0,3,6,9]: box(b,'Dark_Frame',(xx,y,h/2),(.18,.22,h))
        for xx in [-11.5,-5.8,0,5.8,11.5]:
            for yy in [-12,12]: box(b,'Dark_Frame',(xx,yy,h/2),(.5,.45,h))
        for yy in [-6,0,6]:
            for xx in [-12,12]: box(b,'Dark_Frame',(xx,yy,h/2),(.45,.5,h))
        for yy in [-12,12]: box(b,'Dark_Frame',(0,yy,.42),(24,.25,.35))
    def stair(b,h):
        # Front of stair enclosure y=5.0; door centered x=-9.5. Static leaves open along side wall.
        for x,w in [(-11.25,1.5),(-6.75,1.5)]: box(b,'Concrete',(x,5,h/2),(w,.18,h))
        box(b,'Concrete',(-9,5,(h+2.5)/2),(3,.18,h-2.5))
        box(b,'Red_Door',(-10.57,5.48,1.15),(.09,.95,2.3));box(b,'Red_Door',(-7.43,5.48,1.15),(.09,.95,2.3))
        box(b,'White',(-9,4.87,2.65),(1.5,.06,.24))
        box(b,'Concrete',(-9,11.3,h/2),(6,.16,h))
        box(b,'Concrete',(-6.05,8.2,h/2),(.14,6.4,h))
        # landing at half-height in rear; flights ascend toward rear then back toward front.
        n=15 if h>4 else 9; rise=h/(2*n); run=4.5/n
        box(b,'Concrete',(-9,10.65,h/2-.1),(5.7,1.4,.2))
        for i in range(n):
            y=5.45+(i+.5)*run; z=(i+1)*rise
            box(b,'Concrete',(-10.45,y,z-.08),(2.25,run+.015,.16))
            y2=9.95-(i+.5)*run; z2=h/2+(i+1)*rise
            box(b,'Concrete',(-7.55,y2,z2-.08),(2.25,run+.015,.16))
            if i%3==0:
                box(b,'Metal',(-9.25,y,z+.5),(.055,.055,1));box(b,'Metal',(-8.75,y2,z2+.5),(.055,.055,1))
        # short segments form the sloping handrails without requiring separate objects
        for i in range(n):
            y=5.45+(i+.5)*run; z=(i+1)*rise+1
            box(b,'Metal',(-9.25,y,z),(.065,run+.03,.065))
            y2=9.95-(i+.5)*run;z2=h/2+(i+1)*rise+1
            box(b,'Metal',(-8.75,y2,z2),(.065,run+.03,.065))
    def core(b,h):
        # rear wall is segmented to leave doorway into service area and two lift recesses.
        for x,w in [(-5,2),(0,3.4),(4.6,1.8),(10.2,3.6)]: box(b,'Concrete',(x,6.4,h/2),(w,.18,h))
        for x in [-2.6,2.8]:
            box(b,'Metal',(x,6.53,1.3),(1.9,.12,2.6));box(b,'Dark_Frame',(x,6.43,1.3),(.04,.14,2.6))
        # service room, open entry at x=7.3; a basin and sanitary fixture are sculpted, static.
        box(b,'Concrete',(8.3,10.6,h/2),(7.4,.18,h));box(b,'Concrete',(5.3,8.5,h/2),(.18,4.2,h))
        box(b,'White',(9.8,9.6,.52),(1,.5,1.04));box(b,'Metal',(9.8,9.45,1.12),(.07,.07,.25));box(b,'White',(6.4,9.55,.45),(.55,.65,.9))
    def office():
        b=Batch(); slab(b,0);shell(b,3.6);stair(b,3.6);core(b,3.6)
        for x in [-8,-4,0,4,8]:
            for y in [-8,-4,0,3]:
                box(b,'Partition',(x+1.05,y,.65),(.08,2.1,1.3)); box(b,'Desk',(x,y,0.76),(1.8,.85,.09))
                for dx in [-.75,.75]: box(b,'Metal',(x+dx,y,.37),(.06,.65,.74))
                box(b,'Monitor',(x,y+.2,1.14),(.65,.07,.43));box(b,'Screen',(x,y+.155,1.14),(.57,.01,.34));box(b,'Metal',(x,y+.2,.89),(.06,.08,.25))
                box(b,'Monitor',(x,y-.95,.5),(.58,.58,.10));box(b,'Monitor',(x,y-1.18,.84),(.58,.08,.65));box(b,'Metal',(x,y-.95,.25),(.08,.08,.5));box(b,'White',(x+.5,y-.05,.82),(.3,.24,.02))
        for x in [-4,4]:
            for y in [-5,3]: box(b,'Concrete',(x,y,1.8),(.38,.38,3.6))
        return b
    def lobby():
        b=Batch();slab(b,0)
        # sides and rear only: front has actual central entrance opening.
        for x in [-12,12]: box(b,'Glass_Cyan',(x,0,3),(.1,24,6))
        box(b,'Glass_Cyan',(0,12,3),(24,.1,6))
        for x,w in [(-7.5,9),(7.5,9)]: box(b,'Glass_Cyan',(x,-12,3),(w,.1,6))
        box(b,'Glass_Cyan',(0,-12,4.4),(6,.1,3.2))
        for x in [-12,-9,-6,-3,3,6,9,12]: box(b,'Dark_Frame',(x,-12,3),(.35,.28,6))
        box(b,'Dark_Frame',(0,-13.1,3.2),(10,2.4,.25)); stair(b,6);core(b,6)
        box(b,'Desk',(0,-1,.55),(4,1.1,1.1));box(b,'White',(0,-1,1.12),(4.2,1.2,.12))
        for x in [-4,-2,2,4]: box(b,'Metal',(x,2,.5),(.45,1.1,1));box(b,'Dark_Frame',(x,2,1.05),(.5,1.2,.1))
        for i in range(3): box(b,'Concrete',(0,-12.5-i*.4,-.1-i*.2),(9,.5,.2))
        # ramp is a staircase of shallow contiguous slices, visually gradual, geometric not collision certified.
        for i in range(12): box(b,'Concrete',(8,-12.15-i*.35,-.025-i*.05),(2.4,.36,.1))
        return b
    coll=bpy.context.scene.collection
    lobby().emit('Floor_00',coll)
    proto=office();proto.emit('Floor_01',coll)
    originals=[o for o in bpy.context.scene.objects if o.name.startswith('Floor_01_')]
    for i in range(1,30):
        z=6+(i-1)*3.6
        if i==1:
            for o in originals:o.location.z=z
        else:
            for base in originals:
                o=base.copy();o.data=base.data;o.name=base.name.replace('Floor_01_',f'Floor_{i:02}_');coll.objects.link(o);o.location.z=z
    roofz=6+29*3.6; b=Batch();slab(b,roofz)
    for x in [-12,12]:box(b,'Concrete',(x,0,roofz+.55),(.22,24,1.1))
    for y in [-12,12]:box(b,'Concrete',(0,y,roofz+.55),(24,.22,1.1))
    # Elevated helipad, H and segmented circular ring.
    box(b,'Roof',(1,-1,roofz+1.0),(12,12,.5))
    for x in [-4.5,6.5]:
        for y in [-6.5,4.5]:box(b,'Metal',(x,y,roofz+.4),(.35,.35,.8))
    for x in [-.5,2.5]:box(b,'White',(x,-1,roofz+1.26),(.4,4,.03))
    box(b,'White',(1,-1,roofz+1.26),(3.4,.4,.03))
    for i in range(48):
        t=2*math.pi*i/48;box(b,'Yellow',(1+4.5*math.cos(t),-1+4.5*math.sin(t),roofz+1.27),(.35,.35,.025))
    for x in [-8,-5]:
        for y in [-7,-4,-1]:
            box(b,'Metal',(x,y,roofz+.6),(2,2,1.2));box(b,'Dark_Frame',(x,y,roofz+1.23),(1.3,1.3,.08))
    box(b,'Concrete',(8,8.3,roofz+1.5),(5,4,3));box(b,'Metal',(8,6.25,roofz+1.1),(1.2,.08,2.2))
    for x in [8,10]:
        for y in [-8,-6]:box(b,'Metal',(x,y,roofz+.9),(.2,.2,1.8))
    box(b,'Metal',(9,-7,roofz+2),(2.7,2.7,1.6));b.emit('Roof',coll)
    blend=out/'commercial_office_tower.blend';bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    glb=out/'commercial_office_tower.glb';bpy.ops.export_scene.gltf(filepath=str(glb),export_format='GLB',export_tangents=True,export_apply=True)
    raw=glb.read_bytes(); n=struct.unpack_from('<I',raw,12)[0]; doc=json.loads(raw[20:20+n].decode('utf8'))
    tris=0
    for mesh in doc.get('meshes',[]):
        for p in mesh['primitives']:
            count=doc['accessors'][p['indices']]['count'] if 'indices' in p else doc['accessors'][p['attributes']['POSITION']]['count'];tris+=count//3
    corners=[o.matrix_world@Vector(c) for o in bpy.context.scene.objects if o.type=='MESH' for c in o.bound_box]
    lo=[min(v[i] for v in corners) for i in range(3)];hi=[max(v[i] for v in corners) for i in range(3)]
    inv={'asset_id':'commercial_office_tower','model_path':str(glb),'sha256':hashlib.sha256(raw).hexdigest(),'meshes':len(doc.get('meshes',[])),'triangles':tris,'dimensions_blender_xyz':[hi[i]-lo[i] for i in range(3)],'bbox_blender_xyz':[lo,hi],'bbox_export_y_up_expected':[[lo[0],lo[2],-hi[1]],[hi[0],hi[2],-lo[1]]],'floor_count':30,'floor_elevations':[0]+[6+(i-1)*3.6 for i in range(1,30)],'roof_elevation':roofz,'module_node_prefix_map':{'lobby':'Floor_00','offices':['Floor_%02d'%i for i in range(1,30)],'roof':'Roof'},'materials':[m['name'] for m in doc.get('materials',[])],'method':'local procedural Blender/Mixar Python; analytic PBR materials, no external generation','source_refs':[str(REF/r) for r in REFS],'support_openings':'slabs exclude stairwell, front entrance open, service doorway left open, stair floor doors fixed open; repeated U stairs; elevator fronts static','known_limits':['Artistic dimensions not certified; no collision, animations, elevator simulation, gameplay or engine import.','Glass uses opaque analytic PBR for visibility; no physical transparency.','Ramp and rail approximated as discrete boxes; accessibility and stair connectivity not validated.','Roof equipment and interior furnishings are simplified procedural geometry.']}
    (out/'inventory.json').write_text(json.dumps(inv,indent=2,ensure_ascii=False),encoding='utf8'); print('BUILT',json.dumps(inv,ensure_ascii=False))
if __name__=='__main__': main()
