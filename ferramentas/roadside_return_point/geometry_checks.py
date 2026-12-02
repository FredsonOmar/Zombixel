"""Specific geometric evidence on the reimported final roadside GLB."""
import bpy,json,hashlib
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
MODEL=ROOT/'assets/environment_3d/roadside_return_point/ponto_retorno.glb'
OUT=ROOT/'output/roadside-return-point'


def main():
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(MODEL));bpy.context.view_layer.update()
    meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
    named={o.name:o for o in meshes}
    def hit(ob,x,y,z=3):
        inv=ob.matrix_world.inverted();direction=(inv.to_3x3()@Vector((0,0,-1))).normalized()
        ok,p,_,_=ob.ray_cast(inv@Vector((x,y,z)),direction,distance=10)
        return (ob.matrix_world@p).z if ok else None
    def bounds(ob):
        p=[ob.matrix_world@v.co for v in ob.data.vertices]
        return [min(v[i] for v in p) for i in range(3)],[max(v[i] for v in p) for i in range(3)]
    def support(ob,ground):
        lo,hi=bounds(ob);samples=[]
        for fx,fy in ((.5,.5),(.3,.3),(.7,.3),(.3,.7),(.7,.7)):
            x=lo[0]+(hi[0]-lo[0])*fx;y=lo[1]+(hi[1]-lo[1])*fy
            actual=hit(ground,x,y);assert actual is not None
            assert abs(actual-lo[2])<2e-5,(ob.name,'bottom',lo[2],'ground',actual)
            samples.append([x,y,actual])
        return samples
    supports={}
    for name in ('Marker','Retaining 00','Retaining 01','Retaining 02'):
        supports[name]=support(named[name],named['Ground main'])
    for name in ('Rail post 00','Rail post 01'):
        supports[name]=support(named[name],named['Ground outer bank'])
    def channel(objects):
        result=[]
        for x in (2.04,2.175,2.31):
            for y in (-2.25,-1.5,-.5,.5,1.5,2.25):
                hits=[h for ob in objects if (h:=hit(ob,x,y)) is not None]
                assert hits and abs(max(hits)+.24)<2e-5,('channel blocked',x,y,hits)
                result.append([x,y,max(hits)])
        return result
    channel_samples=channel(meshes)
    # Observer controls use the identical region/assertions, without changing export.
    bpy.ops.mesh.primitive_plane_add(size=1,location=(2.175,0,0));cap=bpy.context.object;cap.scale=(.4,5.1,1);bpy.context.view_layer.update()
    try:channel(meshes+[cap]);raise RuntimeError('Synthetic channel cover was not rejected')
    except AssertionError:pass
    bpy.data.objects.remove(cap,do_unlink=True)
    marker=named['Marker'];marker.location.z+=.1;bpy.context.view_layer.update()
    try:support(marker,named['Ground main']);raise RuntimeError('Floating marker control was not rejected')
    except AssertionError:pass
    marker.location.z-=.1;bpy.context.view_layer.update()
    access=[]
    for ix in range(9):
        for iy in range(9):
            x=-2.1+3.5*ix/8;y=-2.4+3.7*iy/8
            hits=[(h,ob.name) for ob in meshes if (h:=hit(ob,x,y)) is not None]
            assert hits and max(hits)[1]=='Ground main',('access blocked',x,y,hits)
            h=max(hits)[0];assert -.3<=h<=.00001
            access.append([x,y,h])
    # Beam reaches both supported posts (designed intersection, not free-floating).
    bl,bh=bounds(named['Rail beam'])
    for name in ('Rail post 00','Rail post 01'):
        pl,ph=bounds(named[name]);assert all(min(bh[i],ph[i])-max(bl[i],pl[i])>0 for i in range(3))
    allpts=[ob.matrix_world@v.co for ob in meshes for v in ob.data.vertices]
    report={'status':'PASS','model_sha256':hashlib.sha256(MODEL.read_bytes()).hexdigest(),'mesh_objects':len(meshes),'support_footprints':supports,'channel_samples':channel_samples,'access_samples':access,'controls':{'synthetic_channel_cover':'REJECTED','floating_marker':'REJECTED'},'bounds_mixar_z_up':[[min(p[i] for p in allpts) for i in range(3)],[max(p[i] for p in allpts) for i in range(3)]],'limits':['Finite support/channel/clearance samples, not collision or navigation','Static render mesh, not civil/structural certification or gameplay respawn']}
    (OUT/'geometry-validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('GEOMETRY PASS',len(supports),'support objects',len(channel_samples),'channel samples',len(access),'access samples')


if __name__=='__main__':main()
