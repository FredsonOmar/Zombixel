"""Independent visible-door and scoped preservation acceptance; predecessor must fail."""
from pathlib import Path
import argparse,importlib.util,json,math
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-photo-door11'
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
t=load('photo11_independent_geometry',ROOT/'ferramentas/soviet_housing/balcony_access_doors10/test_doors.py')
sat=load('photo11_independent_sat',ROOT/'ferramentas/soviet_housing/balcony_access_doors10/test_clearance.py').separated

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--model',type=Path,required=True);parser.add_argument('--baseline',action='store_true');args=parser.parse_args()
    claim=json.loads((UNIT/'claim.json').read_text());d,b,groups,tris,images=t.q.resource_check(args.model);active=t.active(d)
    root=next(i for i in active if d['nodes'][i]['name']==('BalconyDoor_1_left' if args.baseline else 'BalconyDoorPhoto11_1_left'))
    leaf=np.concatenate([t.triangles(d,b,d['nodes'][i],np.zeros(3)) for i in d['nodes'][root]['children']])
    width=float(leaf[:,:,0].max()-leaf[:,:,0].min())
    if args.baseline:print('EXPECTED_RED_PHOTO_DOOR_WIDTH',width,'expected0.70',flush=True)
    assert abs(width-.70)<1e-6,('photo proportion not copied',width)
    old,binary=t.q.read(claim['source_model']);oldactive=t.active(old)
    assert b[:len(binary)]==binary
    for key in ('nodes','meshes','materials','accessors','bufferViews'):assert d[key][:len(old[key])]==old[key],key
    assert d['images'][:len(old['images'])]==old['images']
    removed=[]
    for i in oldactive:
        name=old['nodes'][i]['name']
        changed=name.startswith('BalconyDoor_') or (name.startswith('balcony_door_') and ('_frame_' in name or '_leaf_' in name))
        if changed:
            assert i not in active;removed.append(i)
        else:assert i in active and np.array_equal(active[i],oldactive[i]),name
    assert len(removed)==128,len(removed)
    newnames=[d['nodes'][i]['name'] for i in active if i>=len(old['nodes'])]
    assert not any(word in name.lower() for name in newnames for word in ['transom','curtain','radiator','window','room'])
    for i in active:
        node=d['nodes'][i]
        if '_infill_' not in node.get('name',''):continue
        for primitive in d['meshes'][node['mesh']]['primitives']:
            attrs=primitive['attributes'];pos=t.q.values(d,b,attrs['POSITION']);norm=t.q.values(d,b,attrs['NORMAL']);uv=t.q.values(d,b,attrs['TEXCOORD_0'])
            for point,normal,actual in zip(pos,norm,uv):
                axis=int(np.argmax(abs(normal)));axes=(2,1) if axis==0 else ((0,2) if axis==1 else (0,1))
                assert np.allclose(actual,point[list(axes)]*.5,atol=1e-6),'new infill UVscale differs from neighboring wall'
    count=0;closed=0
    for floor in range(1,5):
        for side,cx in [('left',-8.),('right',8.)]:
            prefix=f'balcony_door11_{floor}_{side}';hinge=next(i for i in active if d['nodes'][i]['name']==f'BalconyDoorPhoto11_{floor}_{side}');pivot=active[hinge]
            assert abs(pivot[0]-(cx+.335))<1e-6 and abs(pivot[1]-(.55+floor*2.7+.18))<1e-6
            names={d['nodes'][i]['name']:i for i in d['nodes'][hinge]['children']}
            glass=next(i for name,i in names.items() if name.endswith('_upper_glass'));glass_tri=t.triangles(d,b,d['nodes'][glass],np.zeros(3));assert np.allclose([glass_tri[:,:,1].min(),glass_tri[:,:,1].max()],[.735,1.825],atol=1e-6)
            panel=next(i for name,i in names.items() if name.endswith('_recessed_lower_panel'));assert abs(t.triangles(d,b,d['nodes'][panel],np.zeros(3))[:,:,2].max()-.012)<1e-6
            plate=next(i for name,i in names.items() if name.endswith('_front_handle_plate'));xyz=t.triangles(d,b,d['nodes'][plate],np.zeros(3));assert xyz[:,:,0].max()<-.64 and xyz[:,:,0].min()>-.69
            moving=[]
            for i in d['nodes'][hinge]['children']:
                xyz=t.triangles(d,b,d['nodes'][i],np.zeros(3)).reshape(-1,3);lo,hi=xyz.min(0),xyz.max(0);moving.append((d['nodes'][i]['name'],(lo+hi)*.5,(hi-lo)*.5))
            fixed=[]
            for i in active:
                n=d['nodes'][i];name=n.get('name','')
                if 'mesh' not in n or '_leaf_' in name:continue
                if name.startswith(f'wall_front_{floor}_') or name.startswith(prefix+'_frame_') or name.startswith(prefix+'_infill_') or name==f'balcony_door_{floor}_{side}_lower_wall':
                    xyz=t.triangles(d,b,n,active[i]).reshape(-1,3);lo,hi=xyz.min(0),xyz.max(0)
                    if hi[0]>=cx-.7 and lo[0]<=cx+.7:fixed.append((name,lo,hi))
            for angle in np.linspace(0,-math.pi*.5,91):
                c,s=math.cos(angle),math.sin(angle);rot=np.array([[c,0,s],[0,1,0],[-s,0,c]])
                for name,center,extent in moving:
                    for other,lo,hi in fixed:
                        assert sat(pivot+rot@center,extent,rot,lo,hi),(floor,side,name,other,float(angle));count+=1
            local=np.concatenate([t.triangles(d,b,d['nodes'][i],np.zeros(3)) for i in d['nodes'][hinge]['children']]);world=local+pivot
            for x in [-.2,0.,.2]:
                for y in [.25,.50,1.,1.65]:assert t.q.z_hit(world,cx+x,pivot[1]+y,'front') is not None;closed+=1
    clip=next(a for a in d['animations'] if a['name']=='BalconyDoorsOpen');assert len(clip['channels'])==8
    for c in clip['channels']:
        s=clip['samplers'][c['sampler']];rot=t.q.values(d,b,s['output']);assert np.allclose(rot[-1],[0,-math.sqrt(.5),0,math.sqrt(.5)],atol=1e-7)
    for p,h in claim['protected'].items():assert t.q.sha(p)==h,p
    assert not sat(np.zeros(3),np.ones(3),np.eye(3),-np.ones(3),np.ones(3))
    report={'passed':True,'doors':8,'triangles':len(tris),'inactive_old_door_nodes':len(removed),'swing_poses_per_door':91,'separation_samples':count,'closed_coverage_samples':closed,'old_resource_prefixes_exact':True,'only_door_and_aperture_infill_changed':True,'no_side_window_transom_room':True,'physical_safety_or_campaign_collision_certification':False}
    print('PHOTO_DOOR11_RESOURCE_GREEN',json.dumps(report))
if __name__=='__main__':main()
