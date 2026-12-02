"""Conservative swept solid OBB/AABB clearance against existing local facade and jambs."""
from pathlib import Path
import importlib.util,json,math
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-access-doors10'
spec=importlib.util.spec_from_file_location('door_independent',Path(__file__).with_name('test_doors.py'));t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t)

def separated(center,extent,rotation,lo,hi):
    target=(lo+hi)*.5;half=(hi-lo)*.5;delta=center-target
    axes=[*np.eye(3),*rotation.T]
    axes += [np.cross(x,y) for x in np.eye(3) for y in rotation.T]
    for axis in axes:
        if np.linalg.norm(axis)<1e-10:continue
        a=np.dot(np.abs(axis),half);b=np.dot(np.abs(axis@rotation),extent)
        if abs(np.dot(delta,axis))>=a+b-1e-7:return True
    return False

def main():
    d,b=t.q.read(UNIT/'raw-a/shell_doors.glb');active=t.active(d);nodes=d['nodes'];count=0
    for floor in range(1,5):
        for side in ['left','right']:
            hi=next(i for i in active if nodes[i]['name']==f'BalconyDoor_{floor}_{side}');pivot=active[hi]
            prefix=f'balcony_door_{floor}_{side}'
            fixed=[]
            for i in active:
                n=nodes[i];name=n.get('name','')
                if 'mesh' not in n or '_leaf_' in name:continue
                if not (name.startswith(f'wall_front_{floor}_') or name.startswith(prefix+'_frame_') or name==prefix+'_lower_wall'):continue
                xyz=t.triangles(d,b,n,active[i]).reshape(-1,3);lo,upper=xyz.min(0),xyz.max(0)
                if upper[0]<pivot[0]-.2 or lo[0]>pivot[0]+1.4:continue
                fixed.append((name,lo,upper))
            moving=[]
            for i in nodes[hi]['children']:
                xyz=t.triangles(d,b,nodes[i],np.zeros(3)).reshape(-1,3);lo,upper=xyz.min(0),xyz.max(0)
                moving.append((nodes[i]['name'],(lo+upper)*.5,(upper-lo)*.5))
            for angle in np.linspace(0,math.pi*.5,91):
                c,s=math.cos(angle),math.sin(angle);rotation=np.array([[c,0,s],[0,1,0],[-s,0,c]])
                for name,center,extent in moving:
                    transformed=pivot+rotation@center
                    for other,lo,upper in fixed:
                        assert separated(transformed,extent,rotation,lo,upper),(floor,side,name,other,float(angle))
                        count+=1
    # Deliberate positive/negative control: a solid centered within a wall must fail.
    assert not separated(np.zeros(3),np.ones(3),np.eye(3),-np.ones(3),np.ones(3))
    assert separated(np.array([3.,0,0]),np.ones(3),np.eye(3),-np.ones(3),np.ones(3))
    result={'passed':True,'doors':8,'poses_per_door':91,'conservative_obb_separation_queries':count,'controls':2,'scope':'Finite geometric samples against local front wall spans and fixed doorframe only; not physical safety, campaign collision or whole-space navigation certification.'}
    with (UNIT/'clearance-validation.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    print('DOOR_CLEARANCE_GREEN',json.dumps(result))

if __name__=='__main__':main()
