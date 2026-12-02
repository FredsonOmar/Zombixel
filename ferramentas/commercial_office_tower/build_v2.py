"""Reference-led commercial tower, local Mixar/bpy, no import-time effects.
Units metres (artistic), Z-up authoring / Y-up glTF. No campaign integration.
"""
from pathlib import Path
import argparse, hashlib, json, math, struct, sys
ROOT=Path('C:/Projects/jogo godot 2')
OWNER='commercial-tower-20261117-current'

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    out=Path(a.out).resolve();out.relative_to(ROOT/'output/commercial-office-tower/staging')
    own=json.loads((ROOT/'ferramentas/commercial_office_tower/ownership.json').read_text(encoding='utf8'))
    if own['owner']!=OWNER or own['asset_id']!='commercial_office_tower' or own['state'] not in ('reserved','delivered'):raise RuntimeError('Foreign or released claim')
    if out.exists():raise FileExistsError(out)
    import bpy
    from mathutils import Vector
    out.mkdir(parents=True)
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    mats={}
    colors=[('Concrete',(.43,.46,.46),0,.8),('Frame',(.12,.155,.17),.55,.34),('Glass',(.23,.48,.53),.18,.16),('Tile',(.63,.65,.62),0,.56),('Wall',(.73,.75,.71),0,.86),('Wood',(.32,.23,.15),0,.62),('Black',(.025,.033,.036),.1,.55),('Screen',(.055,.12,.14),.15,.3),('Red',(.43,.025,.025),.2,.42),('Steel',(.43,.47,.48),.8,.29),('White',(.88,.90,.85),0,.63),('Roof',(.22,.25,.25),0,.84),('Yellow',(.85,.61,.12),0,.68),('Green',(.025,.24,.10),0,.62),('Fabric',(.11,.17,.18),0,.9),('Soil',(.12,.10,.075),0,1)]
    for name,col,metal,rough in colors:
        m=bpy.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*col,1)
        bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*col,1);bs.inputs['Metallic'].default_value=metal;bs.inputs['Roughness'].default_value=rough
        if name=='Glass':
            bs.inputs['Base Color'].default_value=(.10,.30,.36,1)
            bs.inputs['Alpha'].default_value=.68;bs.inputs['Metallic'].default_value=.40
            m.diffuse_color=(.10,.30,.36,.68);m.surface_render_method='DITHERED';m.use_transparency_overlap=False
        if name in ('Concrete','Wall','Roof','Tile'):
            noise=m.node_tree.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=18;noise.inputs['Detail'].default_value=2
            bump=m.node_tree.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.16;bump.inputs['Distance'].default_value=.015
            m.node_tree.links.new(noise.outputs['Fac'],bump.inputs['Height']);m.node_tree.links.new(bump.outputs['Normal'],bs.inputs['Normal'])
            # Analytic shading is saved in the authoring source; portable glTF uses base PBR.
        mats[name]=m
    mats['Partition']=mats['Wall']
    coll=bpy.context.scene.collection
    class Batch:
        def __init__(self):self.data={}
        def face(self,mat,pts):
            v,f=self.data.setdefault(mat,[[],[]]);i=len(v);v.extend(pts);f.append(tuple(range(i,i+len(pts))))
        def box(self,mat,x,y,z,sx,sy,sz):
            if min(sx,sy,sz)<=0:raise ValueError('Nonpositive box')
            x0=x-sx/2;x1=x+sx/2;y0=y-sy/2;y1=y+sy/2;z0=z-sz/2;z1=z+sz/2
            for pts in [[(x0,y0,z0),(x0,y1,z0),(x1,y1,z0),(x1,y0,z0)],[(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)],[(x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1)],[(x1,y0,z0),(x1,y1,z0),(x1,y1,z1),(x1,y0,z1)],[(x1,y1,z0),(x0,y1,z0),(x0,y1,z1),(x1,y1,z1)],[(x0,y1,z0),(x0,y0,z0),(x0,y0,z1),(x0,y1,z1)]]:self.face(mat,pts)
        def beam(self,mat,a,b,r=.035,n=10):
            av=Vector(a);bv=Vector(b);axis=(bv-av).normalized();u=axis.cross(Vector((0,0,1)) if abs(axis.z)<.9 else Vector((0,1,0))).normalized();v=axis.cross(u)
            rings=[[tuple(c+r*(math.cos(2*math.pi*i/n)*u+math.sin(2*math.pi*i/n)*v)) for i in range(n)] for c in (av,bv)]
            self.face(mat,list(reversed(rings[0])));self.face(mat,rings[1])
            for i in range(n):j=(i+1)%n;self.face(mat,[rings[0][i],rings[0][j],rings[1][j],rings[1][i]])
        def wedge(self,mat,x0,x1,y0,y1,z0,z1,bottom):
            # Six oriented faces; ascending ramp in +Y.
            pts=[(x0,y0,bottom),(x1,y0,bottom),(x1,y1,bottom),(x0,y1,bottom),(x0,y0,z0),(x1,y0,z0),(x1,y1,z1),(x0,y1,z1)]
            for q in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:self.face(mat,[pts[i] for i in q])
        def emit(self,prefix,z=0):
            result=[]
            for mat,(verts,faces) in self.data.items():
                me=bpy.data.meshes.new(prefix+'_'+mat);me.from_pydata(verts,[],faces);me.update();me.materials.append(mats[mat])
                ob=bpy.data.objects.new(prefix+'_'+mat,me);coll.objects.link(ob);ob.location.z=z
                # Explicit planar world-scale UV per face, no stretched primitive unwrap.
                uv=me.uv_layers.new(name='UVMap')
                for poly in me.polygons:
                    axis=max(range(3),key=lambda j:abs(poly.normal[j]))
                    for li in poly.loop_indices:
                        q=me.vertices[me.loops[li].vertex_index].co
                        uv.data[li].uv=(q.x,q.y) if axis==2 else ((q.x,q.z) if axis==1 else(q.y,q.z))
                result.append(ob)
            return result
    def text(label,loc,size=.22,rot=(math.pi/2,0,0),mat='White',name='Sign'):
        cu=bpy.data.curves.new(name,'FONT');cu.body=label;cu.size=size;cu.align_x='CENTER';cu.extrude=.0015;cu.space_character=1.1
        ob=bpy.data.objects.new(name,cu);coll.objects.link(ob);ob.location=loc;ob.rotation_euler=rot;cu.materials.append(mats[mat]);bpy.context.view_layer.objects.active=ob;ob.select_set(True);bpy.ops.object.convert(target='MESH');ob.select_set(False)
        # Text geometry does not consume texture maps.
        return ob
    def slab(b,z):
        # Hole over the complete two-flight well; only front landing crosses it.
        b.box('Tile',0,-3.275,z-.15,24,17.45,.3)
        b.box('Tile',3,8.725,z-.15,18,6.55,.3)
    def facade(b,h,lobby=False):
        for axis in (0,1):
            for side in (-1,1):
                # Omit central front ground panels, not merely hide them behind doors.
                for j in range(16):
                    c=-11.25+j*1.5
                    if lobby and axis==1 and side==-1 and abs(c)<2.99:continue
                    pos=(side*12,c,h/2) if axis==0 else(c,side*12,h/2)
                    sz=(.045,1.46,h-.22) if axis==0 else(1.46,.045,h-.22)
                    b.box('Glass',*pos,*sz)
                for j in range(17):
                    c=-12+j*1.5;pos=(side*12.04,c,h/2) if axis==0 else(c,side*12.04,h/2)
                    if lobby and axis==1 and side==-1 and abs(c)<2.99:continue
                    b.box('Frame',*pos,*((.11,.055,h) if axis==0 else(.055,.11,h)))
                for zz in ([.13,2.9,5.9] if lobby else [.12,1.35,3.45]):
                    b.box('Frame',*((side*12.04,0,zz) if axis==0 else(0,side*12.04,zz)),*((.14,24,.065) if axis==0 else(24,.14,.065)))
                for c in (-10.5,-5.25,0,5.25,10.5):
                    if lobby and axis==1 and side==-1 and c==0:continue
                    b.box('Frame',*((side*12.20,c,h/2) if axis==0 else(c,side*12.20,h/2)),.65,.65,h)
                if not lobby:
                    b.box('Frame',*((side*12.08,0,.32) if axis==0 else(0,side*12.08,.32)),*((.20,24,.38) if axis==0 else(24,.20,.38)))
    def double_door(b,x,y,z=0):
        # One pair per full-floor landing, fixed-open pose. Hinges/frame retained.
        for xx in (x-1.04,x+1.04):b.box('Steel',xx,y,z+1.2,.09,.24,2.4)
        b.box('Steel',x,y,z+2.44,2.17,.24,.1)
        for side in (-1,1):
            xx=x+side*.99;yy=y+.52
            b.box('Red',xx,yy,z+.64,.085,1.02,1.28)
            b.box('Red',xx,yy,z+2.19,.085,1.02,.30)
            for edge in (-1,1):b.box('Red',xx,yy+edge*.36,z+1.66,.085,.30,.76)
            b.box('Glass',xx,yy,z+1.66,.035,.42,.76)
            # Clear narrow vision lite on each open leaf, hardware on both faces.
            b.box('Steel',xx-side*.05,yy,z+.3,.018,.94,.38)
            for face in (-1,1):
                b.beam('Steel',(xx+face*.08,yy-.30,z+1.02),(xx+face*.08,yy+.30,z+1.02),.025)
            b.box('Steel',xx,yy+.25,z+2.15,.11,.35,.08)
        b.box('Green',x,y-.14,z+2.67,1.1,.055,.23)
    def stairs(b,h):
        # Landing y=3.65..5.45 keeps a turning strip beyond the open door leaves.
        for x,w in [(-11,2),(-7,2)]:b.box('Concrete',x,3.65,h/2,w,.18,h)
        b.box('Concrete',-9,3.65,(h+2.5)/2,2,.18,h-2.5)
        b.box('Concrete',-6.03,7.825,h/2,.16,8.35,h)
        b.box('Concrete',-9,11.49,h/2,6,.18,h)
        double_door(b,-9,3.65)
        b.box('Concrete',-9,10.675,h/2-.12,5.7,1.45,.24)
        n=20 if h==6 else 12;rise=h/(2*n);run=4.5/n
        for i in range(n):
            z=(i+1)*rise;bottom=i*rise-.18
            b.box('Concrete',-10.45,5.45+(i+.5)*run,(z+bottom)/2,2.25,run,z-bottom)
            z=h/2+(i+1)*rise;bottom=h/2+i*rise-.18
            b.box('Concrete',-7.55,9.95-(i+.5)*run,(z+bottom)/2,2.25,run,z-bottom)
        for xx,ya,yb,za,zb in [(-9.4,5.45,9.95,0,h/2),(-8.6,9.95,5.45,h/2,h)]:
            for lift in (.52,1.04):b.beam('Steel',(xx,ya,za+lift),(xx,yb,zb+lift),.032)
            for t in (0,.25,.5,.75,1):
                yy=ya+(yb-ya)*t;zz=za+(zb-za)*t
                b.beam('Steel',(xx,yy,zz),(xx,yy,zz+1.06),.028)
        for lift in (.52,1.04):
            b.beam('Steel',(-9.4,9.95,h/2+lift),(-8.6,9.95,h/2+lift),.032)
            b.beam('Steel',(-9.4,5.45,h+lift),(-8.6,5.45,h+lift),.032)
    def core(b,h):
        # Two elevator door bays behind the corridor, static doors/shafts, no simulation.
        for x,w in [(-5,2),(-.1,2.6),(5.3,1.5),(10.45,3.1)]:b.box('Wall',x,6.5,h/2,w,.18,h)
        for x in (-2.8,2.6):
            for dx in (-.43,.43):b.box('Steel',x+dx,6.55,1.23,.85,.06,2.46)
            for dx in (-.97,.97):b.box('Frame',x+dx,6.41,1.28,.10,.15,2.56)
            b.box('Frame',x,6.41,2.60,2.04,.15,.12)
            b.box('Wall',x,6.5,(h+2.66)/2,2,.18,h-2.66)
            b.box('Black',x,6.38,2.84,.35,.04,.16);b.box('Steel',x+1.12,6.36,1.2,.1,.05,.28)
            for yy in (8,11.8):b.box('Wall',x,yy,h/2,2.7,.16,h)
        # Service/restroom entry open at x7.8; complete enclosure, no blocking slab at doorway.
        b.box('Wall',5.95,9.2,h/2,.16,5.4,h);b.box('Wall',8.9,11.8,h/2,5.8,.16,h)
        b.box('Wall',7.75,6.5,(h+2.4)/2,2.4,.18,h-2.4)
        for x in (7.1,10):
            b.box('White',x,10.8,.55,.9,.65,1.1);b.beam('Steel',(x,10.8,1.1),(x,10.8,1.36),.025)
            b.box('Steel',x,11.68,1.65,.75,.025,.70)
            b.box('White',x,8.4,.28,.52,.7,.55);b.box('White',x,8.67,.66,.55,.18,.65)
            b.beam('White',(x,8.35,.55),(x,8.35,.62),.27,20)
        b.box('Wall',8.55,8.95,1.05,.09,2.1,2.1)
    def desk(b,x,y):
        b.box('Wood',x,y,.77,1.8,.85,.09)
        for dx in (-.75,.75):b.box('Steel',x+dx,y,.36,.055,.64,.72)
        b.box('Black',x,y+.17,1.12,.61,.065,.38);b.box('Screen',x,y+.13,1.12,.55,.01,.32)
        b.box('Steel',x,y+.17,.91,.045,.07,.23);b.box('Black',x,y+.17,.83,.26,.18,.025)
        b.box('Black',x,y-.17,.83,.43,.15,.025)
        for row in range(3):
            for col in range(7):b.box('Steel',x-.17+col*.055,y-.22+row*.046,.846,.035,.025,.004)
        b.box('Black',x+.56,y-.2,.845,.08,.12,.045)
        b.box('Fabric',x,y-1,.50,.54,.52,.12);b.box('Fabric',x,y-1.24,.85,.53,.09,.62)
        b.beam('Steel',(x,y-1,.08),(x,y-1,.47),.04)
        for k in range(5):
            t=math.tau*k/5;ex=x+.29*math.cos(t);ey=y-1+.29*math.sin(t)
            b.beam('Steel',(x,y-1,.12),(ex,ey,.07),.022);b.beam('Black',(ex-.03,ey,.05),(ex+.03,ey,.05),.045)
        b.box('White',x+.54,y+.12,.835,.28,.22,.025)
        b.box('Partition',x+1.02,y-.25,.65,.07,2.25,1.3)
        b.box('Partition',x,y+.63,.65,2.1,.07,1.3)
    def office():
        b=Batch();slab(b,0);facade(b,3.6);stairs(b,3.6);core(b,3.6)
        for x in (-8,-4,0,4,8):
            for y in (-8.6,-4.8,-1,2.0):desk(b,x,y)
        for x in (-4,4):
            for y in (-6,2):b.box('Concrete',x,y,1.8,.36,.36,3.6)
        for x in (-6,0,6):
            for y in (-6,-.5,4.7):b.box('White',x,y,3.39,1.2,.5,.05)
        return b
    b=Batch();slab(b,0);facade(b,6,True);stairs(b,6);core(b,6)
    # Front entrance with three portal bays, open central pair, glazed fixed sidelights.
    for x in (-2.9,2.9):b.box('Frame',x,-12.06,1.45,.14,.22,2.9)
    b.box('Frame',0,-12.06,2.95,5.94,.22,.14)
    b.box('Glass',0,-12.03,4.48,5.9,.045,2.92)
    for x in (-2.05,2.05):b.box('Glass',x,-12.03,1.4,1.55,.045,2.75)
    for x in (-1.2,1.2):
        b.box('Frame',x,-11.56,1.4,.10,1.05,2.8)
        b.box('Glass',x,-11.56,1.4,.035,.95,2.65)
        b.beam('Steel',(x+.07,-11.7,1),(x+.07,-11.7,1.65),.028)
    b.box('Frame',0,-13.1,3.3,10,2.6,.26)
    for z,w in ((3.45,10.2),(3.12,10.1)):b.box('Steel',0,-13.12,z,w,2.65,.055)
    # Reception L-counter and lobby furniture.
    b.box('Wall',0,-.4,.53,4,.9,1.06);b.box('Wood',0,-.4,1.12,4.15,1,.12)
    b.box('Wall',1.6,.45,.53,.8,.8,1.06);b.box('Wood',1.6,.45,1.12,.95,.82,.12)
    for x in (-1.1,1.1):b.box('Black',x,-.2,1.38,.50,.065,.32);b.box('Steel',x,-.2,1.2,.05,.07,.12)
    for x in (-3.6,-1.2,1.2,3.6):
        b.box('Steel',x,2.8,.5,.35,1.2,1);b.box('Black',x,2.8,1.04,.41,1.25,.08)
        b.beam('Steel',(x,2.65,.9),(x+.65,2.65,.78),.025)
    for side in (-1,1):
        for y in (-6,-3):
            b.box('Fabric',side*8.8,y,.5,2.5,.85,.28);b.box('Fabric',side*8.8,y+.36,.88,2.5,.16,.65)
            for dx in (-1,1):b.box('Steel',side*8.8+dx,y,.2,.08,.65,.4)
    for x in (-8,-4,0,4,8):b.box('White',x,-6,5.7,1.6,.6,.08)
    # Level sidewalk/podium .6 below finished lobby floor; stairs are solid and contiguous.
    b.box('Concrete',0,-2,-.75,29,36,.3)
    for i in range(3):b.box('Concrete',0,-13.15-i*.4,-.1-i*.2,9,1.2+i*.8,.2)
    b.wedge('Concrete',7,9.4,-19,-12.0,-.57,0,-.6)
    for x in (7.05,9.35):
        b.beam('Steel',(x,-18.9,.46),(x,-12.1,1.03),.032)
        for yy in (-18.9,-16.6,-14.3,-12.1):
            zz=-.57+(yy+19)/7*.57;b.beam('Steel',(x,yy,zz),(x,yy,zz+1.05),.028)
    for x in (-9,10.5):
        b.box('Concrete',x,-13.7,-.12,2.2,1.8,.7);b.box('Soil',x,-13.7,.24,2,1.6,.04)
        for dx in (-.6,0,.6):b.beam('Green',(x+dx,-13.7,.3),(x+dx,-13.7,.8),.27,10)
    b.emit('Floor_00')
    text('BUSINESS CENTER',(0,-14.46,3.38),.35,name='Floor_00_EntranceSign')
    originals=office().emit('Floor_01',6)
    for i in range(2,30):
        for base in originals:
            ob=base.copy();ob.data=base.data;ob.name=base.name.replace('Floor_01_',f'Floor_{i:02}_');coll.objects.link(ob);ob.location.z=6+(i-1)*3.6
    for i in range(30):
        zz=0 if i==0 else 6+(i-1)*3.6
        text('EXIT',(-9,3.47,zz+2.61),.15,name=f'Floor_{i:02}_ExitSign')
        text('LOBBY' if i==0 else f'FLOOR {i:02}',(-10.6,3.52,zz+2.0),.19,mat='Frame',name=f'Floor_{i:02}_FloorSign')
    roofz=110.4;b=Batch();slab(b,roofz)
    for x in (-12,12):b.box('Concrete',x,0,roofz+.55,.22,24,1.1)
    for y in (-12,12):b.box('Concrete',0,y,roofz+.55,24,.22,1.1)
    # Stair arrival enclosure continues the actual well. Door opens to existing roof landing.
    for x,w in [(-11,2),(-7,2)]:b.box('Wall',x,3.65,roofz+1.5,w,.18,3)
    b.box('Wall',-9,3.65,roofz+2.75,2,.18,.5);double_door(b,-9,3.65,roofz)
    b.box('Wall',-6.03,7.6,roofz+1.5,.16,7.9,3);b.box('Wall',-9,11.5,roofz+1.5,6,.18,3)
    b.box('Roof',-9,7.6,roofz+3.1,6.2,8.1,.2)
    # Raised helipad, genuine circle segments and H; access stairs/rail at east side.
    b.box('Roof',1,-1,roofz+.95,12,12,.35)
    for x in (-4.5,6.5):
        for y in (-6.5,4.5):b.box('Steel',x,y,roofz+.39,.32,.32,.78)
    for x in (-.5,2.5):b.box('White',x,-1,roofz+1.135,.32,3.8,.025)
    b.box('White',1,-1,roofz+1.135,3.3,.32,.025)
    for i in range(96):
        t=math.tau*i/96;t2=math.tau*(i+1)/96
        b.beam('Yellow',(1+4.65*math.cos(t),-1+4.65*math.sin(t),roofz+1.14),(1+4.65*math.cos(t2),-1+4.65*math.sin(t2),roofz+1.14),.055,6)
    for i in range(6):b.box('Steel',7.15+i*.27,-.9,roofz+(6-i)*.1875-.06,.28,1.1,.12)
    for y in (-1.5,-.3):b.beam('Steel',(7.05,y,roofz+2.15),(8.6,y,roofz+1.03),.027)
    # HVAC units with visible circular fans, protective rings, blades and connected ducts.
    for x in (-9,-6.5):
        for y in (-8,-5,-2):
            b.box('Steel',x,y,roofz+.65,2,2.4,1.3)
            for yy in (y-.55,y+.55):
                b.beam('Black',(x,yy,roofz+1.30),(x,yy,roofz+1.34),.48,24)
                for k in range(3):
                    t=math.tau*k/3;b.beam('Steel',(x,yy,roofz+1.36),(x+.39*math.cos(t),yy+.39*math.sin(t),roofz+1.36),.045,6)
            for k in range(8):b.box('Frame',x-1.01,y,roofz+.18+k*.125,.03,1.95,.035)
    b.box('Steel',-7.8,-9.8,roofz+.45,5.6,.65,.65)
    b.box('Wall',9,8.8,roofz+1.35,4.3,3.5,2.7);b.box('Roof',9,8.8,roofz+2.8,4.5,3.7,.2)
    b.box('Frame',9,7.0,roofz+1.1,1.2,.06,2.2)
    for y in (8,9.5):b.box('Steel',4.8,y,roofz+.5,2,1,.95)
    for x in (8.4,10.6):
        for y in (-8,-5.8):b.beam('Steel',(x,y,roofz),(x,y,roofz+1.6),.055)
    b.beam('Steel',(9.5,-6.9,roofz+1.5),(9.5,-6.9,roofz+3.0),1.35,28)
    # Fixed maintenance ladder at the roof service volume, as reference detail.
    for x in (7.7,8.3):b.beam('Steel',(x,6.95,roofz+.1),(x,6.95,roofz+3.25),.035)
    for k in range(11):b.beam('Steel',(7.7,6.95,roofz+.2+k*.28),(8.3,6.95,roofz+.2+k*.28),.027)
    b.emit('Roof')
    # Bake triangulation for stable topology and exporter tangents.
    for ob in list(bpy.context.scene.objects):
        if ob.type=='MESH' and len(ob.data.uv_layers)==0:
            uv=ob.data.uv_layers.new(name='UVMap')
            for poly in ob.data.polygons:
                axis=max(range(3),key=lambda j:abs(poly.normal[j]))
                for li in poly.loop_indices:
                    q=ob.data.vertices[ob.data.loops[li].vertex_index].co
                    uv.data[li].uv=(q.x,q.y) if axis==2 else((q.x,q.z) if axis==1 else(q.y,q.z))
    import bmesh
    seen=set()
    for ob in bpy.context.scene.objects:
        if ob.type=='MESH' and ob.data.name not in seen:
            seen.add(ob.data.name);bm=bmesh.new();bm.from_mesh(ob.data)
            bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.to_mesh(ob.data);bm.free();ob.data.update()
    bpy.ops.object.select_all(action='SELECT');bpy.context.view_layer.update()
    blend=out/'commercial_office_tower.blend';bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    glb=out/'commercial_office_tower.glb';bpy.ops.export_scene.gltf(filepath=str(glb),export_format='GLB',export_tangents=True,export_yup=True,export_apply=False)
    raw=glb.read_bytes();n=struct.unpack_from('<I',raw,12)[0];doc=json.loads(raw[20:20+n])
    unique=sum(doc['accessors'][p['indices']]['count']//3 for m in doc['meshes'] for p in m['primitives'])
    instanced=sum(sum(doc['accessors'][p['indices']]['count']//3 for p in doc['meshes'][ob['mesh']]['primitives']) for ob in doc['nodes'] if 'mesh'in ob)
    points=[ob.matrix_world@Vector(c) for ob in bpy.context.scene.objects if ob.type=='MESH' for c in ob.bound_box]
    lo=[min(q[i] for q in points) for i in range(3)];hi=[max(q[i] for q in points) for i in range(3)]
    meta={'asset_id':'commercial_office_tower','label':'Edifício comercial — 30 pavimentos','sha256':hashlib.sha256(raw).hexdigest(),'meshes':len(doc['meshes']),'nodes':len(doc['nodes']),'triangles_unique':unique,'triangles_instanced':instanced,'floor_count':30,'floor_elevations':[0]+[6+(i-1)*3.6 for i in range(1,30)],'roof_elevation':110.4,'bbox_blender_xyz':[lo,hi],'dimensions_blender_xyz':[hi[i]-lo[i] for i in range(3)],'coordinate_system':'Z-up source, Y-up glTF; metres; artistic dimensions','node_prefixes':{'floors':'Floor_NN','roof':'Roof'},'door_pose':'one static open red double access per occupied floor plus roof arrival; no embedded animation','materials':len(doc.get('materials',[])),'method':'original locally script-authored geometry in Mixar/bpy; not GUI manual modeling or AI generation','reference_provenance':str(ROOT/'references/commercial_office_tower/provenance.json'),'limitations':['Aesthetic approval pending.','Elevators are static modeled doors/shafts; no lift simulation.','No gameplay/campaign integration, collision or navigation yet.','Glazing uses artistic alpha blending, not physical transmission.','Portable GLB uses analytic base PBR; source procedural micro-bump is not baked.','Repeated office arrangement is an authored interpretation; hidden dimensions not measured or code-certified.']}
    (out/'inventory.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf8');print('BUILT',json.dumps(meta,ensure_ascii=False))
if __name__=='__main__':main()
