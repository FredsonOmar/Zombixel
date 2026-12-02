"""Independent architectural nominal specification; imports neither builder nor model."""
from pathlib import Path
import json
P={}
def box(name,lo,hi,mat,role):
    x,y,z=lo;X,Y,Z=hi
    P[name]={'vertices':[[x,y,z],[X,y,z],[X,Y,z],[x,Y,z],[x,y,Z],[X,y,Z],[X,Y,Z],[x,Y,Z]],'faces':[[0,3,2,1],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]],'material':mat,'role':role}
box('foundation',[-3.2,-2.2,0],[3.2,2.2,.2],'foundation','Ground-supported base')
box('body',[-3,-2,.2],[3,2,3.2],'plaster','Solid closed masonry exterior')
P['hip_roof']={'vertices':[[-3.3,-2.3,3.2],[3.3,-2.3,3.2],[3.3,2.3,3.2],[-3.3,2.3,3.2],[-1,0,4.6],[1,0,4.6]],'faces':[[0,3,2,1],[0,1,5,4],[1,2,5],[2,3,4,5],[3,0,4]],'material':'roof','role':'Closed convex hip-roof volume, four sloping faces and a two-metre ridge'}
box('door_left',[-.68,-2.045,.2],[0,-2,2.35],'door','Left closed opaque door leaf')
box('door_right',[0,-2.045,.2],[.68,-2,2.35],'door_right','Right closed opaque door leaf, subtly darker to expose center division')
box('window_front_left',[-2.38,-2.035,1.15],[-1.22,-2,2.35],'window','Front left opaque cosmetic pane')
box('window_front_right',[1.22,-2.035,1.15],[2.38,-2,2.35],'window','Front right opaque cosmetic pane')
box('window_side_left',[-3.035,-.58,1.15],[-3,.58,2.35],'window','Left side opaque cosmetic pane')
box('window_side_right',[3,-.58,1.15],[3.035,.58,2.35],'window','Right side opaque cosmetic pane')
I=[{'part':'body','support':'foundation','normal':[0,0,1]},{'part':'hip_roof','support':'body','normal':[0,0,1]}]
I += [{'part':name,'support':'body','normal':[0,-1,0]} for name in ('door_left','door_right','window_front_left','window_front_right')]
I += [{'part':'window_side_left','support':'body','normal':[-1,0,0]},{'part':'window_side_right','support':'body','normal':[1,0,0]}]
I += [{'part':name,'support':'foundation','normal':[0,0,1]} for name in ('door_left','door_right')]
I += [{'part':'door_right','support':'door_left','normal':[1,0,0]}]
r={'source_coordinate_system':'Z-up','units':'Artistic nominal metres, revisable','parts':P,'required_interfaces':I,'ground_parts':['foundation'],'opening_volumes':[],'semantics':'Solid closed exterior; opaque face overlays are not doors or window apertures. Roof ridge and four slopes are geometric, not a flat slab. No interior, signage, fixtures, terrain or gameplay.'}
p=Path(__file__).with_name('specification.json')
with p.open('x',encoding='utf8') as f:json.dump(r,f,indent=2,allow_nan=False)
print('NOMINAL_SPEC',p)
