"""Independent drawing values for the first louver candidate, world X/-depth/up."""
import itertools,json,math
from pathlib import Path
parts={}; interfaces=[]
def convert(p): return [p[0],-p[2],p[1]]
def box(name,role,lo,hi):
 parts[name]={'role':role,'vertices':[convert(p) for p in itertools.product(*zip(lo,hi))]}
for side,x in [('left',-.9),('right',.9)]:
 box('foot_'+side,'foot',(x-.13,0,-.28),(x+.13,.06,.28));box('post_'+side,'post',(x-.06,.06,-.09),(x+.06,1.86,.09));interfaces.append({'child':'post_'+side,'support':'foot_'+side,'normal':[0,0,-1]})
for label,y in [('bottom',.13),('top',1.76)]:box('rail_'+label,'rail',(-.84,y,-.075),(.84,y+.10,.075))
angle=math.radians(28);dy=math.sin(angle)*.15;dz=math.cos(angle)*.15;ny=math.cos(angle)*.018/2;nz=-math.sin(angle)*.018/2
for i in range(7):
 y=.37+i*.205; poly=[(y-dy/2-ny,-dz/2-nz),(y+dy/2-ny,dz/2-nz),(y+dy/2+ny,dz/2+nz),(y-dy/2+ny,-dz/2+nz)]
 parts[f'louver_{i:02}']={'role':'louver','vertices':[convert((x,Y,Z)) for x in (-.84,.84) for Y,Z in poly]}
for n in [x for x,p in parts.items() if p['role'] in ('rail','louver')]:
 for side,normal in [('left',[-1,0,0]),('right',[1,0,0])]:interfaces.append({'child':n,'support':'post_'+side,'normal':normal})
gaps=[{'min':[-.75,-.04,.37+i*.205+.08],'max':[.75,.04,.37+i*.205+.12]} for i in range(6)]
c={'world_from_gltf':[[1,0,0,0],[0,0,-1,0],[0,1,0,0],[0,0,0,1]],'parts':parts,'interfaces':interfaces,'angle_degrees':-28,'gaps':gaps}
out=Path(__file__).parent/'contract.json'
if out.exists():raise FileExistsError(out)
out.write_text(json.dumps(c,indent=2,allow_nan=False)+'\n',encoding='utf8')
