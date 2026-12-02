"""Deterministic local Mixar/bpy authoring for three forest props."""
from pathlib import Path
import math, random, json
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output/nature-props-02/staging'
OUT.mkdir(parents=True,exist_ok=True)

def reset():
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    for d in (bpy.data.meshes,bpy.data.materials,bpy.data.curves):
        for x in list(d):
            if x.users==0: d.remove(x)
def mat(n,c,r=.86,texture=None,normal=None):
    m=bpy.data.materials.new(n); m.diffuse_color=(*c,1); m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF'); bs.inputs['Roughness'].default_value=r
    if texture:
        image=bpy.data.images.load(str(OUT/'textures'/texture),check_existing=True); image.pack()
        node=m.node_tree.nodes.new('ShaderNodeTexImage'); node.image=image; node.interpolation='Linear'
        m.node_tree.links.new(node.outputs['Color'],bs.inputs['Base Color'])
    else: bs.inputs['Base Color'].default_value=(*c,1)
    if normal:
        image=bpy.data.images.load(str(OUT/'textures'/normal),check_existing=True); image.pack(); image.colorspace_settings.name='Non-Color'
        node=m.node_tree.nodes.new('ShaderNodeTexImage'); node.image=image; node.interpolation='Linear'
        normal_node=m.node_tree.nodes.new('ShaderNodeNormalMap'); normal_node.inputs['Strength'].default_value=.32
        m.node_tree.links.new(node.outputs['Color'],normal_node.inputs['Color']); m.node_tree.links.new(normal_node.outputs['Normal'],bs.inputs['Normal'])
    return m
def assign(o,m): o.data.materials.append(m); return o
def uv_log(mesh):
    uv=mesh.uv_layers.new(name='UVMap')
    for poly in mesh.polygons:
      vals=[]
      for li in poly.loop_indices:
        co=mesh.vertices[mesh.loops[li].vertex_index].co
        u=math.atan2(co.z-.43,co.y-.05)/(2*math.pi)
        if u<0:u+=1
        vals.append(u)
      if max(vals)-min(vals)>.5: vals=[u+1 if u<.5 else u for u in vals]
      for li,u in zip(poly.loop_indices,vals):
        co=mesh.vertices[mesh.loops[li].vertex_index].co
        uv.data[li].uv=(u,(co.x+1.05)/2.1)
def uv_stump(mesh):
    uv=mesh.uv_layers.new(name='UVMap')
    for poly in mesh.polygons:
      vals=[]
      for li in poly.loop_indices:
        co=mesh.vertices[mesh.loops[li].vertex_index].co
        u=math.atan2(co.y,co.x)/(2*math.pi)
        if u<0:u+=1
        vals.append(u)
      if max(vals)-min(vals)>.5: vals=[u+1 if u<.5 else u for u in vals]
      for li,u in zip(poly.loop_indices,vals):
        co=mesh.vertices[mesh.loops[li].vertex_index].co
        uv.data[li].uv=(u,co.z/1.30)
def cyl(n,a,b,r1,r2,m,verts=16):
    a,b=Vector(a),Vector(b); d=b-a
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=d.length, location=(a+b)/2)
    o=bpy.context.object; o.name=n; o.rotation_euler=d.to_track_quat('Z','Y').to_euler(); return assign(o,m)
def curved_stem(n,base,top,radius,m,seed):
    x,y,z=base; tx,ty,tz=top; seg=16; rings=8; verts=[]; faces=[]
    for k in range(rings+1):
      t=k/rings; cx=x+(tx-x)*t+math.sin(t*math.pi)*(.050*math.sin(seed*1.7)); cy=y+(ty-y)*t+math.sin(t*math.pi)*(.038*math.cos(seed))
      r=radius*(1-.52*t)*(1+.08*math.sin(t*math.pi*2+seed))
      for j in range(seg):
        a=2*math.pi*j/seg; wob=1+.035*math.sin(3*a+seed+t*2)
        verts.append((cx+r*wob*math.cos(a),cy+r*wob*math.sin(a),z+(tz-z)*t))
    for k in range(rings):
      for j in range(seg):
        p=k*seg+j; q=k*seg+(j+1)%seg; faces.append((p,q,q+seg,p+seg))
    faces.extend((tuple(reversed(range(seg))),tuple(rings*seg+j for j in range(seg))))
    me=bpy.data.meshes.new(n+' mesh'); me.from_pydata(verts,[],faces); me.materials.append(m); me.update(); uv=me.uv_layers.new(name='UVMap')
    for li,loop in enumerate(me.loops):
      vi=loop.vertex_index; uv.data[li].uv=((vi%seg)/seg,(vi//seg)/rings)
    for poly in me.polygons: poly.use_smooth=True
    ob=bpy.data.objects.new(n,me); bpy.context.collection.objects.link(ob); return ob
def uvball(n,loc,scale,m,seg=20,rings=12):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, location=loc); o=bpy.context.object; o.name=n; o.scale=scale; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); assign(o,m)
    for p in o.data.polygons: p.use_smooth=True
    return o
def torus(n,loc,major,minor,m,rot=None):
    bpy.ops.mesh.primitive_torus_add(major_radius=major,minor_radius=minor,major_segments=32,minor_segments=8,location=loc,rotation=rot or (0,0,0)); o=bpy.context.object; o.name=n; assign(o,m); return o
def make_log():
    bark=mat('Bark | deep weathered brown',(.105,.040,.016),texture='bark_log_albedo.png',normal='bark_log_normal.png'); bark2=mat('Bark | raised ridges',(.105,.040,.016),texture='bark_log_albedo.png',normal='bark_log_normal.png'); wood=mat('Heartwood | exposed cut',(.37,.20,.085),texture='wood_endgrain_albedo.png')
    # Grounded diagonal trunk, tapering, naturally irregular via gently offset ring loft.
    N=40; rings=64; verts=[]; faces=[]
    for j in range(rings+1):
        t=j/rings; rad=.41*(1-.23*t)
        cx=-1.05+2.1*t; cy=.045*math.sin(t*2.6)+.018*math.sin(t*8.3)
        for i in range(N):
            a=2*math.pi*i/N
            bark_ridges=.075*math.sin(5*a+2.4*t)+.036*math.sin(9*a-4.8*t)+.018*math.sin(17*a+3.1*t)
            split_grooves=max(0.0,math.sin(2*math.pi*(a/(2*math.pi)*13+.19*math.sin(t*8+a*2))))**16
            wav=1+bark_ridges-.045*split_grooves
            end_break=max(0.0,min(1.0,(t-.94)/.06))
            end_r=rad*wav*(1+end_break*(.07*math.sin(5*a+1.1)+.04*math.sin(11*a)))
            verts.append((cx,cy+end_r*math.cos(a),.43+end_r*math.sin(a)))
    for j in range(rings):
      for i in range(N):
        x=j*N+i; y=j*N+(i+1)%N; faces.append((x,y,y+N,x+N))
    me=bpy.data.meshes.new('FallenLog irregular bark loft'); me.from_pydata(verts,[],faces); me.materials.append(bark); me.update(); uv_log(me); ob=bpy.data.objects.new('Main fallen trunk',me); bpy.context.collection.objects.link(ob)
    for p in me.polygons:p.use_smooth=True
    # Close both trunk ends with disks fitted to the exact loft boundary, avoiding a second cylinder/rim.
    for end_idx,reverse in ((0,True),(rings,False)):
      boundary=[verts[end_idx*N+i] for i in range(N)]
      cx=sum(p[0] for p in boundary)/N; cy=sum(p[1] for p in boundary)/N; cz=sum(p[2] for p in boundary)/N
      radius=max(math.hypot(p[1]-cy,p[2]-cz) for p in boundary)
      capverts=list(boundary)+[(cx,cy,cz)]
      if reverse: capfaces=[((i+1)%N,i,N) for i in range(N)]
      else: capfaces=[(i,(i+1)%N,N) for i in range(N)]
      capmesh=bpy.data.meshes.new(f'Cut end grain {end_idx}'); capmesh.from_pydata(capverts,[],capfaces); capmesh.materials.append(wood); capmesh.update()
      capuv=capmesh.uv_layers.new(name='UVMap')
      for li,loop in enumerate(capmesh.loops):
        p=capmesh.vertices[loop.vertex_index].co; capuv.data[li].uv=(.5+(p.y-cy)/(2*radius),.5+(p.z-cz)/(2*radius))
      capobj=bpy.data.objects.new(f'Flush end grain {end_idx}',capmesh); bpy.context.collection.objects.link(capobj)
    # Broken branches are bark-covered snags with small exposed tips.
    for idx,(x,z,s) in enumerate(((-.45,.76,.22),(.24,.79,.15))):
      cyl('Snapped branch stub', (x,.04,z),(x+.10,.04,z+s),.11,.045,bark,20)
      cyl('Pale snapped branch tip',(x+.10,.04,z+s-.01),(x+.105,.04,z+s+.012),.047,.045,wood,12)
    # Moss bubbles omitted; surface remains unobstructed until lichen can be blended into bark.
def make_stump():
    bark=mat('Stump bark | charcoal umber',(.105,.041,.018),texture='bark_stump_albedo.png',normal='bark_stump_normal.png'); cut_side=mat('Cut edge | fresh sapwood',(.39,.23,.11)); cut_top=mat('Cut end grain',(.39,.23,.11),texture='wood_endgrain_albedo.png')
    # Slight flare at root and irregular tapering trunk with slanted cut plane.
    N=64; verts=[]; faces=[]; anchors=[(0,.34,0),(.16,.34,0),(.39,.35,.01),(.68,.36,.045),(1.18,.33,.14)]; levels=[]
    for a,b in zip(anchors,anchors[1:]):
      steps=max(1,math.ceil((b[0]-a[0])/.075))
      for s in range(steps):
        t=s/steps; levels.append(tuple(a[k]*(1-t)+b[k]*t for k in range(3)))
    levels.append(anchors[-1])
    for z,r,tilt in levels:
      for i in range(N):
       a=2*math.pi*i/N
       buttress=0.0
       grooves=.014*math.sin(11*a+z*2.4)+.008*math.sin(19*a-z*3.1)
       wav=1+.025*math.sin(5*a+z*1.8)+.014*math.sin(9*a+1-z*2.2)+buttress+grooves
       top_warp=.010*math.sin(3*a+1.1)+.006*math.sin(7*a-.6)
       verts.append((tilt+ r*wav*math.cos(a),r*wav*math.sin(a),z+top_warp*(z/1.18)+.006*math.cos(a*2)*math.exp(-max(z,0)/.20)))
    for j in range(len(levels)-1):
      for i in range(N):
       x=j*N+i; y=j*N+(i+1)%N; faces.append((x,y,y+N,x+N))
    me=bpy.data.meshes.new('Stump flare bark'); me.from_pydata(verts,[],faces); me.materials.append(bark); me.update(); uv_stump(me); ob=bpy.data.objects.new('Weathered stump body',me); bpy.context.collection.objects.link(ob)
    for p in me.polygons:p.use_smooth=True
    stump_body_verts=list(verts)
    # Keep the base compact; isolated exposed-root projections read as wedges in the current prop scale.
    # Cap the exact irregular upper bark loop with an end-grain fan; avoid a separate floating cylinder.
    capverts=[(stump_body_verts[(len(levels)-1)*N+i][0],stump_body_verts[(len(levels)-1)*N+i][1],stump_body_verts[(len(levels)-1)*N+i][2]+.002) for i in range(N)]
    capverts.append((.14,0,1.182)); center_idx=N
    capfaces=[(i,(i+1)%N,center_idx) for i in range(N)]
    capmesh=bpy.data.meshes.new('Integrated stump end-grain disk'); capmesh.from_pydata(capverts,[],capfaces); capmesh.materials.append(cut_top); capmesh.update()
    capuv=capmesh.uv_layers.new(name='UVMap')
    for li,loop in enumerate(capmesh.loops):
      co=capmesh.vertices[loop.vertex_index].co; capuv.data[li].uv=(.5+(co.x-.14)/.68,.5+co.y/.68)
    capobj=bpy.data.objects.new('Integrated end grain',capmesh); bpy.context.collection.objects.link(capobj)
    # No detached moss spheres; lichen will be added only as texture if it reads naturally.
def make_mushrooms():
    stem=mat('Mushroom stems | ivory tan',(.43,.32,.19)); gill=mat('Gill ridges | muted umber',(.20,.13,.075)); gill_plate=mat('Gill plate | muted warm tan',(.34,.25,.16)); cap1=mat('Caps | pale honey tan',(.62,.40,.23),texture='mushroom_ochre_albedo.png'); cap2=mat('Caps | russet tan',(.74,.46,.29),texture='mushroom_russet_albedo.png'); ground=mat('Leaf litter',(.12,.075,.028)); leaf=mat('Dry leaves',(.25,.15,.045)); host_bark=mat('Decayed host bark',(.10,.055,.028),texture='bark_log_albedo.png',normal='bark_log_normal.png')
    # A small irregular decayed branch supports the fruiting cluster, as in the source photo.
    hn=32; hr=32; hv=[]; hf=[]
    for j in range(hr+1):
      t=j/hr; cx=-.52+1.04*t; rad=.17*(1-.20*t)+.012*math.sin(t*8)
      for i in range(hn):
        a=2*math.pi*i/hn; wav=1+.045*math.sin(5*a+3*t)+.025*math.sin(9*a-5*t)
        hv.append((cx,.02+rad*wav*math.cos(a),.18+rad*wav*math.sin(a)))
    for j in range(hr):
      for i in range(hn):
        a=j*hn+i; b=j*hn+(i+1)%hn; hf.append((a,b,b+hn,a+hn))
    hm=bpy.data.meshes.new('Fruiting decayed branch'); hm.from_pydata(hv,[],hf); hm.materials.append(host_bark); hm.update(); uv_log(hm)
    host=bpy.data.objects.new('Short decayed host branch',hm); bpy.context.collection.objects.link(host)
    for p in hm.polygons:p.use_smooth=True
    for end,reverse in ((0,True),(hr,False)):
      boundary=[hv[end*hn+i] for i in range(hn)]; cy=sum(p[1] for p in boundary)/hn; cz=sum(p[2] for p in boundary)/hn
      capv=list(boundary)+[(hv[end*hn][0],cy,cz)]; capf=[((i+1)%hn,i,hn) if reverse else (i,(i+1)%hn,hn) for i in range(hn)]
      cm=bpy.data.meshes.new('Weathered branch end'); cm.from_pydata(capv,[],capf); cm.materials.append(host_bark); cm.update(); cuv=cm.uv_layers.new(name='UVMap')
      for li,loop in enumerate(cm.loops):
        co=cm.vertices[loop.vertex_index].co; cuv.data[li].uv=(.5+(co.y-cy)/.36,.5+(co.z-cz)/.36)
      co=bpy.data.objects.new('Weathered branch end',cm); bpy.context.collection.objects.link(co)
    # Nine clustered agaric forms; vary cap profile, stem bend, and lean within one visual family.
    specs=[(-.24,-.12,.83,.19,.15,cap1),(-.06,-.02,1.00,.215,.17,cap2),(.17,-.14,.92,.18,.14,cap1),(.32,.04,.79,.16,.12,cap2),(-.30,.13,.75,.15,.12,cap2),(-.12,.19,.91,.185,.145,cap1),(.10,.18,.80,.155,.115,cap2),(.30,.20,.71,.14,.105,cap1),(.01,-.31,.67,.13,.10,cap2)]
    # Stems emerge from the irregular upper surface of the host branch.
    for i,(x,y,h,rx,rz,cm) in enumerate(specs):
      bend=(.015+ .012*math.sin(i*1.7), .010*math.cos(i*1.3))
      curved_stem(f'Pale stem {i+1}',(x*.72,.02+y*.42,.31),(x+bend[0],y+bend[1],h+rz*.36),rx*.22,stem,i+1)
      # Build a shallow concave gill plate that follows the cap underside instead of a floating disk.
      gseg=32; grings=8; gverts=[(x,y,h+rz*.38)]; gfaces=[]
      for ri in range(1,grings+1):
        t=ri/grings
        for gj in range(gseg):
          ga=2*math.pi*gj/gseg; rr=rx*.86*t
          gverts.append((x+rr*math.cos(ga),y+rr*math.sin(ga),h+rz*(.38+.34*t*t)))
      for gj in range(gseg): gfaces.append((0,1+gj,1+(gj+1)%gseg))
      for ri in range(1,grings):
        inner=1+(ri-1)*gseg; outer=1+ri*gseg
        for gj in range(gseg):
          a=inner+gj; b=inner+(gj+1)%gseg; c=outer+(gj+1)%gseg; d=outer+gj
          gfaces.extend(((a,d,c),(a,c,b)))
      gm=bpy.data.meshes.new(f'Concave gill plate {i+1}'); gm.from_pydata(gverts,[],gfaces); gm.materials.append(gill_plate); gm.update(); guv=gm.uv_layers.new(name='UVMap')
      for li,loop in enumerate(gm.loops):
        co=gm.vertices[loop.vertex_index].co; guv.data[li].uv=(.5+(co.x-x)/(2*rx),.5+(co.y-y)/(2*rx))
      go=bpy.data.objects.new(f'Concave gill plate {i+1}',gm); bpy.context.collection.objects.link(go)
      # Narrow radial ridges provide visible lamellae without a heavy, spoked cartoon pattern.
      lverts=[]; lfaces=[]; lcount=24; lsteps=6
      for gj in range(lcount):
        ga=2*math.pi*gj/lcount; start=len(lverts)
        for ri in range(lsteps+1):
          t=.12+.56*ri/lsteps; rr=rx*t; half=rx*.004*(.35+.65*t)
          for side in (-1,1):
            q=ga+side*half/max(rr,.001); lverts.append((x+rr*math.cos(q),y+rr*math.sin(q),h+rz*(.38+.34*t*t)+.0015))
        for ri in range(lsteps):
          a=start+ri*2; b=a+1; c=a+3; d=a+2; lfaces.append((a,d,c,b))
      lm=bpy.data.meshes.new(f'Radial gill ridges {i+1}'); lm.from_pydata(lverts,[],lfaces); lm.materials.append(gill); lm.update()
      lo=bpy.data.objects.new(f'Radial gill ridges {i+1}',lm); bpy.context.collection.objects.link(lo)
      # Convex natural cap with a softly rolled rim over the modeled concave gill surface.
      # Profile starts at the narrow crown and reaches the flared outer lip.
      profiles=[[(.055,.67),(.18,.69),(.34,.74),(.52,.82),(.69,.91),(.84,.99),(.95,.98),(1.0,.92)],
                [(.04,.82),(.16,.85),(.31,.89),(.49,.94),(.68,.98),(.84,1.0),(.96,.97),(1.0,.92)],
                [(.05,.62),(.18,.66),(.34,.73),(.52,.84),(.71,.94),(.87,1.0),(.97,.96),(1.0,.87)],
                [(.04,.76),(.17,.79),(.33,.84),(.52,.91),(.70,.97),(.86,.99),(.96,.94),(1.0,.88)],
                [(.05,.72),(.18,.74),(.35,.78),(.53,.86),(.72,.94),(.88,.98),(.97,.94),(1.0,.86)]]
      ringspec=profiles[i%len(profiles)]
      seg=32; verts=[]; faces=[]
      for rad,zf in ringspec:
        for j in range(seg):
          a=2*math.pi*j/seg; wob=1+.030*math.sin(3*a+i*.8)+.012*math.sin(5*a-i*.4)
          tilt=.014*math.sin(a*2+i*.7)+.007*math.sin(a*5-i)
          verts.append((x+rx*rad*wob*math.cos(a),y+rx*rad*wob*math.sin(a),h-rz*.12+rz*zf+tilt*rad))
      for ri in range(len(ringspec)-1):
        for j in range(seg):
          a=ri*seg+j; b=ri*seg+(j+1)%seg; faces.append((a,b,b+seg,a+seg))
      faces.append(tuple(range((len(ringspec)-1)*seg,len(ringspec)*seg)))
      # Close the cap apex with a single center vertex rather than leaving a hole.
      verts.append((x,y,h-rz*.12+rz)); pole=len(verts)-1
      for j in range(seg): faces.append((pole,(j+1)%seg,j))
      me=bpy.data.meshes.new(f'Cap dome {i+1}'); me.from_pydata(verts,[],faces); me.materials.append(cm); me.update(); uv=me.uv_layers.new(name='UVMap')
      for li,loop in enumerate(me.loops):
        co=me.vertices[loop.vertex_index].co; uv.data[li].uv=(.5+(co.x-x)/(2*rx),.5+(co.y-y)/(2*rx))
      cap=bpy.data.objects.new(f'Natural cap {i+1}',me); bpy.context.collection.objects.link(cap)
      for p in me.polygons:p.use_smooth=True

def build():
  designs=[('nature_fallen_log','fallen_log.glb',make_log),('nature_tree_stump','tree_stump.glb',make_stump),('nature_mushroom_cluster','mushroom_cluster.glb',make_mushrooms)]
  for aid,filename,fn in designs:
    reset(); random.seed(211); fn()
    glb=OUT/filename
    bpy.ops.object.select_all(action='SELECT'); bpy.context.view_layer.objects.active=bpy.context.selected_objects[0]
    bpy.ops.export_scene.gltf(filepath=str(glb),export_format='GLB')
    print('EXPORTED',aid,glb,glb.stat().st_size)
if __name__=='__main__': build()
