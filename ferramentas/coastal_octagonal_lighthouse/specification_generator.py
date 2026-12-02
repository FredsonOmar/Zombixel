"""Independent design contract; does not inspect/import the builder or GLB."""
import json,math
from pathlib import Path
P={}; I=[]; roles={}
def add(n,v,f,m,role,support=None,normal=None):
 P[n]={'vertices':v,'faces':f,'material':m}; roles[n]=role
 if support: I.append({'part':n,'support':support,'normal':normal})
def octagon(r,z): return [[r*math.cos((2*i+1)*math.pi/8),r*math.sin((2*i+1)*math.pi/8),z] for i in range(8)]
def block(n,r,s,z,t,m,role,support=None):
 v=octagon(r,z)+octagon(s,t); f=[list(reversed(range(8))),list(range(8,16))]+[[i,(i+1)%8,(i+1)%8+8,i+8] for i in range(8)]
 add(n,v,f,m,role,support,[0,0,1])
def ext(n,poly,d,m,role,support,normal):
 # orient boundary toward extrusion
 def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
 a=[poly[1][i]-poly[0][i] for i in range(3)]; b=[poly[2][i]-poly[1][i] for i in range(3)]
 if sum(x*y for x,y in zip(cross(a,b),d))<0: poly=poly[::-1]
 k=len(poly); v=poly+[[p[i]+d[i] for i in range(3)] for p in poly]; f=[list(reversed(range(k))),list(range(k,2*k))]+[[i,(i+1)%k,(i+1)%k+k,i+k] for i in range(k)]
 add(n,v,f,m,role,support,normal)
def radius(z):return 1.16-(z-.32)*.30/5.53
block('plinth',1.4,1.4,0,.32,'stone','Grounded octagonal plinth')
block('tower_lower',radius(.32),radius(2.65),.32,2.65,'ivory','Lower tapered tower','plinth')
block('tower_band',radius(2.65),radius(3.75),2.65,3.75,'terracotta','Single band continuous taper','tower_lower')
block('tower_upper',radius(3.75),radius(5.85),3.75,5.85,'ivory','Upper tapered tower','tower_band')
block('cornice',1.09,1.09,5.85,6.15,'stone','Supported upper cornice','tower_upper')
block('lantern_housing',.83,.83,6.15,7.35,'lantern','Opaque lantern enclosure','cornice')
add('pyramidal_roof',octagon(.94,7.35)+[[0,0,8]], [list(reversed(range(8)))]+[[i,(i+1)%8,8] for i in range(8)],'terracotta','Solid low pyramidal roof','lantern_housing',[0,0,1])
for i in range(8):
 mid=(i+1)*math.pi/4; nx,ny=math.cos(mid),math.sin(mid); tx,ty=-ny,nx; x=.83*nx*math.cos(math.pi/8); y=.83*ny*math.cos(math.pi/8); w=.035
 poly=[[x-tx*w,y-ty*w,6.23],[x+tx*w,y+ty*w,6.23],[x+tx*w,y+ty*w,7.27],[x-tx*w,y-ty*w,7.27]]
 ext('mullion_%02d'%i,poly,[nx*.035,ny*.035,0],'trim','External face-mounted mullion','lantern_housing',[nx,ny,0])
c=math.cos(math.pi/8); k=.30/5.53*c
poly=[[-.29,-radius(.4)*c,.4],[.29,-radius(.4)*c,.4],[.29,-radius(1.95)*c,1.95],[-.29,-radius(1.95)*c,1.95]]
ext('door_panel',poly,[0,-.045,.045*k],'door','Closed cosmetic face panel, no aperture','tower_lower',[0,-1/math.sqrt(1+k*k),k/math.sqrt(1+k*k)])
out={'source_coordinate_system':'Z-up','units':'nominal metres, artist chosen, revisable','parts':P,'required_interfaces':I,'ground_parts':['plinth'],'opening_volumes':[],'part_functions':roles,'flags':{'winding':'outward','continuous_taper':'r(z)=1.16-(z-.32)*.30/5.53','pyramidal_roof':'closed base and apex, convex','independence':'Authored from nominal design; not loaded by builder or derived from GLB'}}
p=Path(__file__).with_name('specification.json'); assert not p.exists(); p.write_text(json.dumps(out,indent=2,allow_nan=False),encoding='utf8'); print(p)
