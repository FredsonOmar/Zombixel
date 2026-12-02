"""Local procedural helipad staging recipe. Run in Mixar with -- round-a|round-b."""
import bpy, math, sys, json, hashlib, struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
OWNER='bus-guardhouse-dock-gantry-continuous'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def guard():
    c=json.loads((ROOT/'ferramentas/concrete_helipad/ownership.json').read_text(encoding='utf8'))
    if (c['asset_id'],c['owner'],c['status']) not in [('concrete_helipad',OWNER,'reserved'),('concrete_helipad',OWNER,'delivered_pending_visual_review')]: raise RuntimeError('Ownership not available')
def material(name,color,roughness):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=roughness
    return m
def objmesh(name,verts,faces,mat):
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update()
    ob=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(ob);ob.data.materials.append(mat);return ob
def box(name,loc,dim,mat):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc);ob=bpy.context.object;ob.name=name;ob.dimensions=dim
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if mat: ob.data.materials.append(mat)
    return ob
def main():
    guard();args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    if len(args)!=1 or args[0] not in ('round-a','round-b'):raise ValueError('Expected -- round-a|round-b')
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    concrete=material('Concrete analytic mineral gray',(0.32,0.34,0.32),.9)
    paint=material('Aged ivory marking analytic',(0.80,0.79,0.69),.8)
    marker=material('Muted ochre marker analytic',(0.43,0.32,0.16),.84)
    a=6.5;b=a*(math.sqrt(2)-1);p=[(-b,-a),(b,-a),(a,-b),(a,b),(b,a),(-b,a),(-a,b),(-a,-b)]
    verts=[(x,y,z) for z in (0,.22) for x,y in p];faces=[tuple(reversed(range(8))),tuple(range(8,16))]+[(i,(i+1)%8,(i+1)%8+8,i+8) for i in range(8)]
    deck=objmesh('Deck',verts,faces,concrete)
    # Genuine recessed, shallow joints near perimeter, not decals.
    for axis in (0,1):
        for c in (-5.5,5.5):
            loc=(c,0,.22) if axis==0 else (0,c,.22);dims=(.018,14,.012) if axis==0 else (14,.018,.012)
            cutter=box('cut',loc,dims,None);bpy.context.view_layer.objects.active=deck
            mod=deck.modifiers.new('Shallow cut','BOOLEAN');mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=cutter
            bpy.ops.object.modifier_apply(modifier=mod.name);bpy.data.objects.remove(cutter,do_unlink=True)
    # +Z in glTF is -Y in authoring coordinates: ramp outer edge at y=-8.5.
    x=1.2;y0=-8.5;y1=-6.5
    v=[(-x,y0,0),(x,y0,0),(x,y1,0),(-x,y1,0),(-x,y0,.005),(x,y0,.005),(x,y1,.22),(-x,y1,.22)]
    f=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    objmesh('Approach',v,f,concrete)
    for n,x,y,dx,dy in [('H_Left',-1,0,.32,3),('H_Right',1,0,.32,3),('H_Bar',0,0,1.68,.32)]: box(n,(x,y,.2205),(dx,dy,.001),paint)
    # Closed sector solids: adjacent sectors meet by faces without overlaps.
    for i in range(16):
        t0=2*math.pi*i/16;t1=2*math.pi*(i+1)/16;r0=4.15;r1=4.27
        v=[(r*math.cos(t),r*math.sin(t),z) for z in (.22,.221) for r,t in ((r0,t0),(r1,t0),(r1,t1),(r0,t1))]
        objmesh('Ring_%02d'%i,v,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],paint)
    for i,ang in enumerate((30,95,145,210,330)):
        t=math.radians(ang);box('Marker_%02d'%i,(5.1*math.cos(t),5.1*math.sin(t),.235),(.18,.18,.03),marker)
    guard();out=ROOT/'output/concrete-helipad'/args[0];out.mkdir(parents=True,exist_ok=True);model=out/'heliponto_concreto.glb'
    bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(model),export_format='GLB',export_yup=True,export_apply=True,export_animations=False)
    raw=model.read_bytes();length,typ=struct.unpack_from('<I4s',raw,12);doc=json.loads(raw[20:20+length]);tri=sum(doc['accessors'][p['indices']]['count']//3 for m in doc['meshes'] for p in m['primitives'])
    recipe=Path(__file__).resolve();meta={'id':'concrete_helipad','owner':OWNER,'label':'Heliponto de concreto','sha256':sha(model),'meshes':len(doc['meshes']),'triangles':tri,'materials':len(doc.get('materials',[])),'sources':[],'recipe_sha256':sha(recipe),'visual_approval':False,'method':'local Mixar bpy; analytic materials without textures or normal maps','scope':'Original artistic prop only; no aviation, structural or operational certification.'}
    model.with_suffix('.asset.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False)+'\n',encoding='utf8');print('BUILD',args[0],json.dumps(meta))
if __name__=='__main__':main()
