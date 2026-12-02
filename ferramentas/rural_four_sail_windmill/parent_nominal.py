"""Independent parent acceptance contract, never imported by the authoring builder.
The worker specification is also its build input, so it is not independent QA.
This separate formula-based contract fixes the reviewed artistic design and rotor.
No candidate or worker specification is read to derive expected geometry.
"""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'ferramentas/rural_four_sail_windmill'


def expected():
    parts={}
    octagon=[(-.5,-1.2),(.5,-1.2),(1.2,-.5),(1.2,.5),(.5,1.2),(-.5,1.2),(-1.2,.5),(-1.2,-.5)]
    def prism(name,profile,lo,hi,role):
        n=len(profile)
        parts[name]=dict(vertices=[[x,y,z] for z in (lo,hi) for x,y in profile],faces=[list(reversed(range(n))),list(range(n,2*n))]+[[i,(i+1)%n,(i+1)%n+n,i+n] for i in range(n)],material=role)
    def box(name,lo,hi,role):
        x,y,z=lo;X,Y,Z=hi
        prism(name,[(x,y),(X,y),(X,Y),(x,Y)],z,Z,role)
    prism('plinth',[(x*1.12,y*1.12) for x,y in octagon],0,.35,'masonry')
    prism('tower',octagon,.35,5.8,'masonry')
    roof_profile=[(x*1.14,y*1.14) for x,y in octagon]
    prism('roof_eaves',roof_profile,5.8,6.08,'wood')
    parts['roof_cap']=dict(vertices=[[x,y,6.08] for x,y in roof_profile]+[[0,0,7.15]],faces=[list(reversed(range(8)))]+[[i,(i+1)%8,8] for i in range(8)],material='wood')
    box('axle',[-.16,-1.52,4.19],[.16,-1.2,4.51],'wood')
    box('hub',[-.3,-1.8,4.05],[.3,-1.52,4.65],'wood')
    box('arm_1',[-.1,-1.96,4.55],[.1,-1.8,6.85],'wood')
    box('sail_1',[.05,-2.04,4.9],[.75,-1.96,6.7],'cloth')
    # Exact quarter turns around the Y-axis at hub height 4.35, no trig drift.
    def rotate(v,turns):
        x,y,z=v;z-=4.35
        for _ in range(turns):x,z=-z,x
        return [x,y,z+4.35]
    for turn in (1,2,3):
        for prefix in ('arm','sail'):
            original=parts[prefix+'_1']
            parts[prefix+'_'+str(turn+1)]=dict(vertices=[rotate(v,turn) for v in original['vertices']],faces=original['faces'],material=original['material'])
    required=[dict(part='tower',support='plinth',normal=[0,0,1]),dict(part='roof_eaves',support='tower',normal=[0,0,1]),dict(part='roof_cap',support='roof_eaves',normal=[0,0,1]),dict(part='axle',support='tower',normal=[0,-1,0]),dict(part='hub',support='axle',normal=[0,-1,0])]
    for i in range(1,5):
        required += [dict(part='arm_'+str(i),support='hub',normal=[0,-1,0]),dict(part='sail_'+str(i),support='arm_'+str(i),normal=[0,-1,0])]
    return dict(id='rural_four_sail_windmill',source_coordinate_system='Z-up',units='artistic metres, revisable',parts=parts,required_interfaces=required,ground_parts=['plinth'],opening_volumes=[],materials={'masonry':dict(baseColorLinear=[.53,.47,.36,1],metallic=0,roughness=.92),'wood':dict(baseColorLinear=[.19,.105,.05,1],metallic=0,roughness=.88),'cloth':dict(baseColorLinear=[.78,.72,.59,1],metallic=0,roughness=.96)},independence='Parent formula-based acceptance contract, not consumed by builder and not derived from exported triangles; worker specification remains build input only.')


def main():
    target=SOURCE/'parent-nominal.json'
    with target.open('x',encoding='utf8') as f:json.dump(expected(),f,indent=2,allow_nan=False)
    print('PARENT_INDEPENDENT_NOMINAL_WRITTEN',target)
if __name__=='__main__':main()
