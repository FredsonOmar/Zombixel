"""Negative controls for the independent world-triangle observer."""
import importlib.util, json
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
s=importlib.util.spec_from_file_location('tower_geometry',ROOT/'ferramentas/industrial_cooling_tower/geometry.py'); m=importlib.util.module_from_spec(s); s.loader.exec_module(m)
a=m.g.load_triangles(ROOT/'output/industrial-cooling-tower/candidate.glb')
results={}
def run(name,change,expected):
 data={k:v.copy() for k,v in a.items()}; change(data); r=m.validate(data); results[name]={'rejected':not r['ok'],'errors':r['errors']}; assert not r['ok'] and any(expected in x for x in r['errors']),name
assert m.validate(a)['ok']
def cap(d): d['CAP']=np.array([[[-1,9, -1],[1,9,-1],[1,9,1]],[[-1,9,-1],[1,9,1],[-1,9,1]]],float)
def blocked(d):
 # Narrow vertical plane inside one sampled intake radial line.
 from math import cos,sin,pi
 a=pi/12; c,s=cos(a),sin(a); points=[]
 for r,y,t in [(2.5,.4,-.2),(2.5,1.2,-.2),(2.5,1.2,.2),(2.5,.4,.2)]: points.append([c*r-s*t,y,s*r+c*t])
 d['BLOCK']=np.array([[points[0],points[1],points[2]],[points[0],points[2],points[3]]])
def floatpost(d): d['SUPPORT_00'][:,:,1]+=.08
def flip(d): d['SHELL'][0]=d['SHELL'][0][[0,2,1]]
for name,fn,expected in [('cap',cap,'cavity'),('blocked',blocked,'blocked'),('floating',floatpost,'support contact'),('flipped',flip,'winding')]: run(name,fn,expected)
print(json.dumps(results,indent=2))
