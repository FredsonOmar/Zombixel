"""Geometric acceptance on the seven actual GLBs reimported into Mixar."""
import bpy
import hashlib
import json
from pathlib import Path
from mathutils import Vector, Matrix

ROOT=Path(__file__).resolve().parents[2]
ASSETS=ROOT/'assets/environment_3d/hospital_door_kit'
IDS=['room_closed','room_open','room_damaged','double_closed','double_open','fire_closed','fire_open']


def bounds(ob):
    vs=[ob.matrix_world @ v.co for v in ob.data.vertices]
    return Vector([min(p[i] for p in vs) for i in range(3)]),Vector([max(p[i] for p in vs) for i in range(3)])


def overlap(a,b):
    al,ah=bounds(a);bl,bh=bounds(b)
    return [min(ah[i],bh[i])-max(al[i],bl[i]) for i in range(3)]


def supports(a,b):
    return min(overlap(a,b))>=-2e-6


def ray(ob,origin,direction):
    inv=ob.matrix_world.inverted()
    return ob.ray_cast(inv @ origin,(inv.to_3x3() @ direction).normalized(),distance=4)[0]


def main():
    rows=[]; snapshots={}
    for slug in IDS:
        bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
        path=ASSETS/(slug+'.glb');bpy.ops.import_scene.gltf(filepath=str(path));bpy.context.view_layer.update()
        meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
        frames=[o for o in meshes if o.name.startswith('Frame')]
        leaves=[o for o in meshes if o.name.startswith('Leaf')]
        assert len(frames)==3 and leaves
        # Exact overlap of axis-aligned geometry at the delivered 0/90-degree states.
        for i,a in enumerate(frames):
            for b in frames[i+1:]:assert min(overlap(a,b))<2e-6,('overlapping jamb/lintel',slug,a.name,b.name)
        for leaf in leaves:
            for frame in frames:assert min(overlap(leaf,frame))<2e-6,('leaf-frame intersection',slug,leaf.name,frame.name,overlap(leaf,frame))
        if slug.startswith('double'):
            for a in [o for o in leaves if o.name.startswith('Leaf0_')]:
                for b in [o for o in leaves if o.name.startswith('Leaf1_')]:assert min(overlap(a,b))<2e-6,('opposite leaves intersect',slug,a.name,b.name)
        count=2 if slug.startswith('double') else 1
        for i in range(count):
            parts=[o for o in leaves if o.name.startswith('Leaf%d_'%i)]
            panels=[o for o in parts if any(o.name.startswith('Leaf%d_%s'%(i,s)) for s in ['Lower','Upper','VisionLeft','VisionRight','Panel'])]
            for part in parts:
                if '_HandleMount' in part.name or '_KickPlate' in part.name or '_BarSupport' in part.name:
                    assert any(supports(part,p) for p in panels),('unsupported fixture',slug,part.name)
                elif '_Handle' in part.name:
                    assert any(supports(part,p) for p in parts if '_HandleMount' in p.name),('unsupported handle',slug,part.name)
                elif '_PushBar' in part.name:
                    assert sum(supports(part,p) for p in parts if '_BarSupport' in p.name)==2,('unsupported pushbar',slug,part.name)
            if not slug.endswith('open') and not slug.startswith('fire'):
                glass=next(o for o in parts if '_Glass' in o.name)
                lo,hi=bounds(glass);cx=(lo.x+hi.x)/2;cz=(lo.z+hi.z)/2
                for dx in (-.075,0,.075):
                    for dz in (-.20,0,.20):
                        origin=Vector((cx+dx,-1,cz+dz));direction=Vector((0,1,0))
                        assert ray(glass,origin,direction),('missing glass',slug)
                        assert not any(ray(ob,origin,direction) for ob in panels),('visor capped by opaque geometry',slug)
        if slug.endswith('open'):
            w=1.9 if slug.startswith('double') else 1.08
            for ix in range(9):
                for iz in range(9):
                    x=-(w/2-.15)+2*(w/2-.15)*ix/8;z=.15+1.85*iz/8
                    origin=Vector((x,-2,z));direction=Vector((0,1,0))
                    assert not any(ray(ob,origin,direction) for ob in frames+leaves),('open passage blocked',slug,x,z)
        if slug=='room_damaged':
            lower=next(o for o in leaves if o.name=='Leaf0_Lower')
            ps=[lower.matrix_world @ v.co for v in lower.data.vertices]
            front=[v.y for v in ps if v.y<.02]
            assert max(front)-min(front)>.010,'damage is not an actual sheet deformation'
            assert not any('DentCrease' in o.name for o in meshes),'overlay marks remain'
        snapshots[slug]={'points':{o.name:[list(o.matrix_world @ v.co) for v in o.data.vertices] for o in meshes},'pivots':{o.name:list(o.location) for o in bpy.context.scene.objects if o.name.startswith('HingePivot')}}
        rows.append({'id':slug,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'frame_leaf_intersections':0,'hardware_support':'PASS','visor_rays':'not applicable' if slug.startswith('fire') else ('covered by state geometry comparison' if slug.endswith('open') else 'PASS'),'open_passage_samples':81 if slug.endswith('open') else 0})
    for kind in ('room','double','fire'):
        a=snapshots[kind+'_closed'];b=snapshots[kind+'_open']
        assert a['points'].keys()==b['points'].keys()
        for name,pa in a['points'].items():
            pb=b['points'][name]
            assert len(pa)==len(pb)
            if name.startswith('Leaf'):
                leaf=int(name[4]);pivot=Vector(a['pivots']['HingePivot_'+str(leaf)])
                rot=Matrix.Rotation((-1 if leaf==0 else 1)*3.141592653589793/2,3,'Z')
                pa=[list(pivot+rot @ (Vector(v)-pivot)) for v in pa]
            assert max((Vector(x)-Vector(y)).length for x,y in zip(pa,pb))<1e-5,('state moved incorrect geometry',kind,name)
    report={'status':'PASS','models':rows,'checks':['No positive-volume frame/frame, leaf/frame or opposite-leaf AABB overlap at delivered orthogonal states','Physical contact of mounts/kickplates/bar supports with panels and handles/bars with supports','3x3 glass and opaque-panel ray samples per closed visor','9x9 unobstructed passage ray samples per open state','All leaf vertices rotate around recorded hinge; fixed geometry unchanged','Damaged lower sheet deformed inward, not attached mark geometry'],'limits':['Tests inspect delivered static states, not a continuous opening sweep','Passage and visor tests use explicit finite samples, not gameplay navigation or certification','Godot, collision, runtime integration and human aesthetic approval not established']}
    (ASSETS/'geometry-validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('GEOMETRY_VALIDATION',json.dumps(report))


if __name__=='__main__':main()
