"""Local scripted hospital door kit. Run with Mixar --python build.py."""
import bpy, math, json, hashlib
from pathlib import Path
from mathutils import Matrix
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'assets/environment_3d/hospital_door_kit'
TEX=ROOT/'assets/residential_quality/textures/white_plaster_02'

def material(name,color,metal=0,rough=.65,texture=False):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*color,1); p.inputs['Metallic'].default_value=metal; p.inputs['Roughness'].default_value=rough
    if texture:
        for filename,kind in [('white_plaster_02_paint_calibrated_1k.png','color'),('white_plaster_02_nor_gl_1k.jpg','normal')]:
            img=bpy.data.images.load(str(TEX/filename),check_existing=True); n=m.node_tree.nodes.new('ShaderNodeTexImage'); n.image=img
            if kind=='color': m.node_tree.links.new(n.outputs['Color'],p.inputs['Base Color'])
            else:
                img.colorspace_settings.name='Non-Color'; norm=m.node_tree.nodes.new('ShaderNodeNormalMap'); norm.inputs['Strength'].default_value=.15; m.node_tree.links.new(n.outputs['Color'],norm.inputs['Color']); m.node_tree.links.new(norm.outputs['Normal'],p.inputs['Normal'])
    return m

def box(name,center,size,mat,parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1,location=center); o=bpy.context.object; o.name=name; o.dimensions=size; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(mat)
    if parent:
        o.parent=parent; o.matrix_parent_inverse=Matrix.Identity(4); o.location=parent.matrix_world.inverted() @ o.location
    return o

def dented_panel(name,left,right,bottom,top,mat,parent):
    """A closed sheet with an actual shallow inward dent, not added marks."""
    nx,nz=28,40; verts=[]; faces=[]
    for side in range(2):
        for j in range(nz+1):
            z=bottom+(top-bottom)*j/nz
            for i in range(nx+1):
                x=left+(right-left)*i/nx
                edge=math.sin(math.pi*i/nx)**2*math.sin(math.pi*j/nz)**2
                broad=math.exp(-((x-.10)/.19)**2-((z-.72)/.19)**2)
                crease=math.exp(-((x+.10+(z-.57)*.40)/.075)**2-((z-.57)/.12)**2)
                y=-.0225+edge*(.018*broad+.009*crease) if side==0 else .0225
                verts.append((x,y,z))
    layer=(nx+1)*(nz+1)
    for j in range(nz):
        for i in range(nx):
            k=j*(nx+1)+i
            faces.append((k,k+1,k+nx+2,k+nx+1))
            faces.append((layer+k+nx+1,layer+k+nx+2,layer+k+1,layer+k))
    perimeter=list(range(nx+1))+[j*(nx+1)+nx for j in range(1,nz+1)]+[nz*(nx+1)+i for i in range(nx-1,-1,-1)]+[j*(nx+1) for j in range(nz-1,0,-1)]
    for a,b in zip(perimeter,perimeter[1:]+perimeter[:1]):
        faces.append((b,a,layer+a,layer+b))
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update()
    ob=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(ob);ob.data.materials.append(mat)
    ob.parent=parent;ob.matrix_parent_inverse=Matrix.Identity(4)
    inv=parent.matrix_world.inverted()
    for v in mesh.vertices:v.co=inv @ v.co
    for polygon in mesh.polygons:polygon.use_smooth=polygon.index<2*nx*nz
    uv=mesh.uv_layers.new(name='UVMap')
    for polygon in mesh.polygons:
        for k in polygon.loop_indices:
            point=parent.matrix_world @ mesh.vertices[mesh.loops[k].vertex_index].co
            # Map thin side walls across thickness to avoid zero-area UVs.
            uv.data[k].uv=(point.x,point.z) if polygon.index<2*nx*nz else ((point.y+.0225)*20,point.x+point.z)
    return ob

def build(kind,state):
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    paint=material('Painted steel',(.55,.61,.60),.22,.67,True); frame=material('Frame steel',(.34,.39,.39),.55,.48); plate=material('Brushed protection',(.39,.42,.42),.7,.4); glass=material('Vision glass',(.27,.41,.43),.15,.22); dark=material('Gasket',(.06,.075,.075),.05,.8)
    w=1.9 if kind=='double' else 1.08; h=2.20; bar=.07
    for x in (-w/2+bar/2,w/2-bar/2): box('Frame jamb',(x,0,(h-bar)/2),(bar,.15,h-bar),frame)
    box('Frame lintel',(0,0,h-bar/2),(w,.15,bar),frame)
    count=2 if kind=='double' else 1; inside=w-2*bar; leafw=(inside-.025)/count; z0=.025; top=h-bar-.02; leafh=top-z0
    for i in range(count):
        left= -w/2+bar+.006+i*(leafw+.013); right=left+leafw; hinge=left if i==0 else right
        pivot=bpy.data.objects.new('HingePivot_'+str(i),None); bpy.context.collection.objects.link(pivot); pivot.location=(hinge,-.035,0); bpy.context.view_layer.update()
        def part(n,x,z,sx,sz,ma,depth=.045,y=0): return box('Leaf%d_%s'%(i,n),(x,y,z),(sx,depth,sz),ma,pivot)
        center=(left+right)/2
        if kind!='fire':
            vw=.24 if kind=='room' else .22; vh=.62; vz=1.54; vl=center-vw/2; vr=center+vw/2; lo=vz-vh/2; hi=vz+vh/2
            if state=='damaged': dented_panel('Leaf%d_Lower'%i,left,right,z0,lo,paint,pivot)
            else: part('Lower',center,(z0+lo)/2,leafw,lo-z0,paint)
            part('Upper',center,(top+hi)/2,leafw,top-hi,paint)
            part('VisionLeft',(left+vl)/2,vz,vl-left,vh,paint); part('VisionRight',(vr+right)/2,vz,right-vr,vh,paint)
            part('Glass',center,vz,vw-.012,vh-.012,glass,.009)
            for x in (vl+.006,vr-.006): part('VisionTrim',x,vz,.012,vh,frame,.055)
            for z in (lo+.006,hi-.006): part('VisionTrim',center,z,vw,.012,frame,.055)
        else: part('Panel',center,(z0+top)/2,leafw,leafh,paint)
        for side in (-1,1):
            y=side*.0255
            part('KickPlate',center,.21,leafw-.05,.31,plate,.006,y)
            if kind=='fire':
                for x in (left+.15,right-.15): part('BarSupport',x,1.01,.045,.10,frame,.065,side*.055)
                part('PushBar',center,1.01,leafw-.25,.035,plate,.035,side*.09)
            else:
                x=right-.12 if i==0 else left+.12
                part('HandleMount',x,1.02,.055,.15,frame,.016,side*.0285)
                part('Handle',x-.055 if i==0 else x+.055,1.035,.12,.025,plate,.028,side*.049)
        for z in (.28,1.10,1.92):
            box('Hinge_%d'%i,(hinge,-.035,z),(.035,.07,.10),plate)
        if state=='open': pivot.rotation_euler.z=math.radians(-90 if i==0 else 90)
    bpy.context.view_layer.update()
    OUT.mkdir(parents=True,exist_ok=True); dest=OUT/(kind+'_'+state+'.glb')
    bpy.ops.export_scene.gltf(filepath=str(dest),export_format='GLB',export_tangents=True,export_apply=True)
    return dest

def main():
    for kind,states in [('room',['closed','open','damaged']),('double',['closed','open']),('fire',['closed','open'])]:
        for state in states:
            p=build(kind,state); print('BUILT',p,hashlib.sha256(p.read_bytes()).hexdigest())
if __name__=='__main__': main()
