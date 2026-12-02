"""Independent nominal design contract; does not read builder or exported model."""
import json, math
from pathlib import Path
T=Path(__file__).resolve().parent; out=T/'nominal-spec.json'
if out.exists() or out.is_symlink(): raise FileExistsError(out)
N=16
def circle(r,z): return [[r*math.cos((2*i+1)*math.pi/16),r*math.sin((2*i+1)*math.pi/16),z] for i in range(N)]
def solid(r,z0,z1,material):
 return {'vertices':circle(r,z0)+circle(r,z1),'faces':[list(reversed(range(N))),list(range(N,2*N))]+[[i,(i+1)%N,(i+1)%N+N,i+N] for i in range(N)],'material':material}
parts={'plinth':solid(2.3,0,.2,'mineral'),'body':solid(2,.2,3.2,'offwhite'),'cornice':solid(2.15,3.2,3.4,'cornice')}
vertices=sum((circle(2*math.cos(j*math.pi/10),3.4+2*math.sin(j*math.pi/10)) for j in range(5)),[])+[[0,0,5.4]]
faces=[list(reversed(range(N)))]; material=['dome_bluegrey']
for j in range(4):
 for i in range(N):
  faces.append([16*j+i,16*j+(i+1)%16,16*(j+1)+(i+1)%16,16*(j+1)+i]); material.append('shutter_dark' if i in (10,11) else 'dome_bluegrey')
for i in range(N): faces.append([64+i,64+(i+1)%16,80]); material.append('shutter_dark' if i in (10,11) else 'dome_bluegrey')
parts['dome']={'vertices':vertices,'faces':faces,'material':'dome_bluegrey','per_face_material':material}
y=-2*math.cos(math.pi/16); poly=[[-.34,y,.2],[.34,y,.2],[.34,y,1.94],[-.34,y,1.94]]; v=poly+[[x,yy-.045,z] for x,yy,z in poly]
parts['door_panel']={'vertices':v,'faces':[[3,2,1,0],[4,5,6,7]]+[[i,(i+1)%4,(i+1)%4+4,i+4] for i in range(4)],'material':'door'}
spec={'asset_id':'small_astronomical_observatory','source_coordinate_system':'Z-up','units':'metres artistic revisable','parts':parts,'required_interfaces':[{'part':'body','support':'plinth','normal':[0,0,1]},{'part':'cornice','support':'body','normal':[0,0,1]},{'part':'dome','support':'cornice','normal':[0,0,1]},{'part':'door_panel','support':'body','normal':[0,-1,0]}],'ground_parts':['plinth'],'opening_volumes':[],'notes':['16 sectors; five latitude rings at 0,18,36,54,72 degrees plus apex; closed bottom','Dark sectors 10 and 11 on existing dome faces only, a closed cosmetic shutter, not an opening or mechanism','Door is a thin solid exterior panel seated on front face; no aperture or hardware','No interior, telescope, windows, stairs, railings, terrain, animation, lights, collision or gameplay']}
with out.open('x',encoding='utf8') as f: json.dump(spec,f,indent=2,allow_nan=False)
print(out)
