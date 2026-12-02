"""Generate street kit locally with Mixar's Blender-compatible bpy."""
import bpy, math, json, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'assets/environment_3d/urban_street_kit'
prov=json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text())
asphalt=next(a for a in prov['assets'] if a['asset_id']=='asphalt_03')
concrete=json.loads((ROOT/'assets/residential_quality/textures/dirty_concrete/PROVENANCE.json').read_text())
sources=list(asphalt['maps'].values())+concrete['files']
for s in sources:
    assert hashlib.sha256((ROOT/s['path']).read_bytes()).hexdigest()==s['sha256'], s['path']

def mat(name, entries):
    m=bpy.data.materials.new(name); m.use_nodes=True
    n=m.node_tree.nodes; l=m.node_tree.links; p=n.get('Principled BSDF')
    for role,entry in entries.items():
        pth=ROOT/entry['path']
        if role=='diffuse': pth=OUT/'derived'/('asphalt_gray.png' if name=='Asphalt 03' else 'concrete_soft.png')
        tex=n.new('ShaderNodeTexImage'); tex.image=bpy.data.images.load(str(pth),check_existing=True)
        if role!='diffuse': tex.image.colorspace_settings.name='Non-Color'
        if role=='diffuse': l.new(tex.outputs['Color'],p.inputs['Base Color'])
        elif role=='roughness': l.new(tex.outputs['Color'],p.inputs['Roughness'])
        else:
            normal=n.new('ShaderNodeNormalMap'); normal.inputs['Strength'].default_value=.65
            l.new(tex.outputs['Color'],normal.inputs['Color']); l.new(normal.outputs['Normal'],p.inputs['Normal'])
    p.inputs['Metallic'].default_value=0
    return m
A=mat('Asphalt 03',asphalt['maps'])
C=mat('Dirty concrete',dict(zip(['diffuse','normal_opengl','roughness'],concrete['files'])))
G=bpy.data.materials.new('Curb pale concrete'); G.diffuse_color=(.35,.35,.35,1); G.use_nodes=True; G.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.35,.35,.35,1); G.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.9
# Common connection: 6 m carriageway, 0.2 m bevelled curbs, 1.8 m sidewalks.
# Score joints are geometry, not dark polygons painted over the concrete.
BASE = .08
PROFILE = [(-5,.15),(-4.1,.15),(-3.2,.15),(-3.04,.15),(-3,0),
           (3,0),(3.04,.15),(3.2,.15),(4.1,.15),(5,.15)]

def joint_coords(lo, hi, centers, half=.008):
    return sorted({lo,hi,*[v for c in centers for v in (c-half,c,c+half) if lo<v<hi]})

def score(value, centers, depth=.009, half=.008):
    return max((depth*max(0,1-abs(value-c)/half) for c in centers),default=0)

def add_mesh(name, verts, faces, materials):
    # Close the actual surface along every open boundary, with a real underside.
    top_count=len(verts)
    edge_count={}
    for face in faces:
        for a,b in zip(face,face[1:]+face[:1]):
            key=tuple(sorted((a,b)))
            edge_count.setdefault(key,[]).append((a,b))
    assert all(len(v)<=2 for v in edge_count.values())
    verts=[(x,y,z+BASE) for x,y,z in verts]+[(x,y,0) for x,y,z in verts]
    top_faces=list(faces); top_materials=list(materials)
    faces+= [tuple(i+top_count for i in reversed(face)) for face in top_faces]
    materials+= [0]*len(top_faces)
    for edges in edge_count.values():
        if len(edges)==1:
            a,b=edges[0]
            faces.append((b,a,a+top_count,b+top_count));materials.append(2)
    mesh=bpy.data.meshes.new(name); mesh.from_pydata(verts,[],faces); mesh.update()
    mesh.materials.append(A); mesh.materials.append(C); mesh.materials.append(G)
    for polygon,material_index in zip(mesh.polygons,materials):
        polygon.material_index=material_index
    # Grooves and ramp cells are not all planar: triangulate before choosing
    # a per-face UV projection, so the export never creates degenerate UVs.
    import bmesh
    bm=bmesh.new();bm.from_mesh(mesh)
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    bm.to_mesh(mesh);bm.free();mesh.update()
    obj=bpy.data.objects.new(name,mesh); bpy.context.collection.objects.link(obj)
    uv=mesh.uv_layers.new(name='UVMap')
    for p in mesh.polygons:
        for li in p.loop_indices:
            v=mesh.vertices[mesh.loops[li].vertex_index].co
            normal=p.normal
            if abs(normal.z)>.5: value=(v.x/2.05,v.y/2.05)
            elif abs(normal.x)>.5: value=(v.y/2.05,v.z/2.05)
            else: value=(v.x/2.05,v.z/2.05)
            uv.data[li].uv=value
    import bmesh
    bm=bmesh.new();bm.from_mesh(mesh)
    assert all(e.is_manifold for e in bm.edges), name+' has an open edge'
    assert bm.calc_volume(signed=True)>0, name+' winding is inward'
    bm.free()
    return obj

def straight(alley=False):
    verts=[]; faces=[]; mats=[]
    seams=[-3.75,-2.5,-1.25,0,1.25,2.5,3.75]
    xs=joint_coords(-5,5,seams)
    if alley: xs=sorted(set(xs+[-4,-2,2,4]))
    ys=joint_coords(-5,5,[-4.1,4.1])
    ys=sorted(set(ys+[y for y,z in PROFILE]))
    for x in xs:
        # The service alley narrows to 3 m, with tapered shoulders; mouths stay 6 m.
        half_width=1.5+1.5*max(0,min(1,(abs(x)-2)/2)) if alley else 3
        for y in ys:
            z=0 if abs(y)<=3 else min(.15,(abs(y)-3)/.04*.15)
            if abs(y)>3.2:
                z-=max(score(x,seams),score(y,[-4.1,4.1]))
            elif abs(y)>3.04:
                z-=score(x,seams,depth=.004)
            if abs(y)<=3.2:
                yy=y/3*half_width if abs(y)<=3 else math.copysign(half_width+abs(y)-3,y)
            else:
                yy=math.copysign(half_width+.2+(abs(y)-3.2)*(5-half_width-.2)/1.8,y)
            verts.append((x,yy,z))
    n=len(ys)
    for i in range(len(xs)-1):
        for j in range(n-1):
            a=i*n+j; faces.append((a,a+n,a+n+1,a+1))
            y=abs((ys[j]+ys[j+1])/2)
            mats.append(0 if y<3 else (2 if y<3.2 else 1))
    add_mesh('Tapered_service_alley' if alley else 'Jointed_straight_street',verts,faces,mats)

def corner():
    # Quarter-annulus centred at (-5,-5); its two radial ends reproduce the exact mouth profile.
    seam_angles=[math.pi*i/16 for i in range(1,8)]
    angles=sorted(set([math.pi*i/64 for i in range(33)]+
                     [v for a in seam_angles for v in (a-.001,a,a+.001)]))
    radii=sorted(set([0,1.8,1.96,2,8,8.04,8.2,10]+[2+i*.5 for i in range(13)]+
                    joint_coords(0,10,[.9,9.1])))
    nr=len(radii)-1;verts=[(-5,-5,.15)];faces=[];mats=[]
    for a in angles:
        for r in radii[1:]:
            z=0 if 2<=r<=8 else min(.15,(2-r)/.04*.15 if r<2 else (r-8)/.04*.15)
            if r<1.8 or r>8.2:
                z-=max(score(r,[.9,9.1]),score(a,seam_angles,half=.001))
            verts.append((-5+r*math.cos(a),-5+r*math.sin(a),z))
    for i in range(len(angles)-1):
        u=1+i*nr; v=u+nr
        faces.append((0,u,v)); mats.append(1)
        for j in range(nr-1):
            faces.append((u+j,u+j+1,v+j+1,v+j))
            r=(radii[j+1]+radii[j+2])/2
            mats.append(0 if 2<r<8 else (2 if 1.8<r<2 or 8<r<8.2 else 1))
    add_mesh('Jointed_quarter_arc',verts,faces,mats)

def cross():
    # Partition the plane into cells rather than overlaying two street planes.
    grid=sorted(set([-5,-4,-3.2,-3.04,-3,-2,0,2,3,3.04,3.2,4,5]+
                    joint_coords(-5,5,[-4.1,4.1])))
    verts=[]; faces=[]; mats=[]
    for x in grid:
        for y in grid:
            # Paving occupies four quadrants. Lower a short strip at each intersection corner.
            d=min(abs(x),abs(y)); h=max(0,min(1,(d-3)/.04))*.15
            ramp=max(abs(x),abs(y)); factor=max(0,min(1,(ramp-3.2)/.8))
            # Preserve exact profile on boundary mouths.
            h*=factor
            if d>3.2:
                h-=max(score(x,[-4.1,4.1]),score(y,[-4.1,4.1]))*factor
            verts.append((x,y,h))
    n=len(grid)
    for i in range(n-1):
        for j in range(n-1):
            a=i*n+j; faces.append((a,a+n,a+n+1,a+1))
            x=(grid[i]+grid[i+1])/2; y=(grid[j]+grid[j+1])/2
            mats.append(0 if min(abs(x),abs(y))<3 else (2 if min(abs(x),abs(y))<3.2 else 1))
    add_mesh('Jointed_crossroads_four_ramps',verts,faces,mats)

for name in ('straight','corner','crossroads','alley'):
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    {'straight':lambda:straight(False),'alley':lambda:straight(True),'corner':corner,'crossroads':cross}[name]()
    folder=OUT/name; folder.mkdir(parents=True,exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(folder/'model.glb'),export_format='GLB',export_tangents=True,export_yup=True)
    mesh=bpy.context.scene.objects[0].data
    triangles=sum(len(p.vertices)-2 for p in mesh.polygons)
    data={'name':name,'label':{'straight':'Rua reta','corner':'Curva de 90 graus','crossroads':'Cruzamento','alley':'Beco de serviço com afunilamento'}[name],'units':'metres (artistic proposal)','coordinate_note':'glTF Y up; source Mixar Z up; base 0, roadway 0.08','footprint_m':[10,10],'road_width_m':6,'alley_center_width_m':3 if name=='alley' else None,'sidewalk_width_m':1.8,'curb_width_m':0.2,'curb_height_m':0.15,'sha256':hashlib.sha256((folder/'model.glb').read_bytes()).hexdigest(),'meshes':1,'triangles':triangles,'method':'Local script-authored Mixar geometry, not GUI modeling','closed_volume':True,'scored_joints':True,'source_maps':[{'path':s['path'],'sha256':s['sha256']} for s in sources],'license':'CC0-1.0 Poly Haven','limitations':['No collision, LOD or UV2 lightmap','Ramps only at crossroads; artistic dimensions, not certified accessibility','Alley is a narrowed through passage, not a dead end','Artistic acceptance and engine import pending']}
    (folder/'metadata.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
    (folder/'asset.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
    print('BUILT',name,data['sha256'])
