from pathlib import Path
import hashlib,json
ROOT=Path('C:/Projects/jogo godot 2')
OUT=ROOT/'output/louvered-weather-instrument-shelter'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def guard():
 p=ROOT/'ferramentas/louvered_weather_instrument_shelter/ownership.json';d=json.loads(p.read_text(encoding='utf8'))
 assert d['id']=='louvered_weather_instrument_shelter' and d['owner']=='fountain-follow-on-louvered-shelter'
 assert not OUT.is_symlink() and OUT.resolve().parent==(ROOT/'output').resolve()
 return p
def safe_file(n):
 guard();p=OUT/n
 assert not p.is_symlink() and p.resolve().parent==OUT.resolve()
 return p

import numpy as np
def nominal_meshes():
 out={}
 def mesh(n,v,f):
  out[n]=np.array([[v[face[0]],v[face[i]],v[face[i+1]]] for face in f for i in range(1,len(face)-1)],dtype=float)
 def box(n,x0,x1,y0,y1,z0,z1):
  v=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
  mesh(n,v,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
 def prism(n,axis,a,b,profile):
  v=[((u,p,q) if axis==0 else (q,u,p)) for u in (a,b) for p,q in profile]
  mesh(n,v,[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)])
 for x,s in [(-.45,'L'),(.45,'R')]:
  for y,t in [(-.325,'F'),(.325,'B')]:
   box('foot_'+s+t,x-.09,x+.09,y-.09,y+.09,0,.12)
   box('leg_'+s+t,x-.045,x+.045,y-.045,y+.045,.12,.55)
   box('post_'+s+t,x-.045,x+.045,y-.045,y+.045,.61,1.53)
 for y,t in [(-.325,'F'),(.325,'B')]:box('underrail_'+t,-.405,.405,y-.045,y+.045,.40,.49)
 for x,s in [(-.45,'L'),(.45,'R')]:box('underrail_'+s,x-.045,x+.045,-.28,.28,.40,.49)
 box('raised_floor',-.495,.495,-.37,.37,.55,.61)
 for y,t in [(-.325,'front_door'),(.325,'back')]:
  box('sill_'+t,-.405,.405,y-.045,y+.045,.61,.68);box('upper_'+t,-.405,.405,y-.045,y+.045,1.46,1.53)
  for i in range(5):
   z=.71+i*.145;prism(t+'_louver_%02d'%i,0,-.405,.405,[(y-.042,z),(y+.042,z+.055),(y+.042,z+.082),(y-.042,z+.027)])
 for x,s in [(-.45,'left'),(.45,'right')]:
  box('sill_'+s,x-.045,x+.045,-.28,.28,.61,.68);box('upper_'+s,x-.045,x+.045,-.28,.28,1.46,1.53)
  for i in range(5):
   z=.71+i*.145;prism(s+'_louver_%02d'%i,1,-.28,.28,[(z,x-.042),(z+.027,x-.042),(z+.082,x+.042),(z+.055,x+.042)])
 for x,s in [(-.45,'L'),(.45,'R')]:prism('roof_wedge_'+s,0,x-.045,x+.045,[(-.37,1.53),(.37,1.53),(.37,1.64),(-.37,1.55)])
 z=lambda y:1.55+(y+.37)*(.09/.74)
 prism('single_slope_roof',0,-.6,.6,[(-.475,z(-.475)),(.475,z(.475)),(.475,z(.475)+.08),(-.475,z(-.475)+.08)])
 return out
