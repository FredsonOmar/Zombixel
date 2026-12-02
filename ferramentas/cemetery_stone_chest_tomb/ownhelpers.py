"""Independent nominal geometry and protected staging helpers, source Z-up metres."""
from pathlib import Path
import hashlib,json
import numpy as np
ROOT=Path('C:/Projects/jogo godot 2');OUT=ROOT/'output/cemetery-stone-chest-tomb'
SOURCE=ROOT/'ferramentas/cemetery_stone_chest_tomb'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def guard():
 p=SOURCE/'ownership.json';d=json.loads(p.read_text(encoding='utf8'))
 assert d['id']=='cemetery_stone_chest_tomb' and d['owner']=='fountain-follow-on-stone-tomb'
 assert not OUT.is_symlink() and OUT.resolve().parent==(ROOT/'output').resolve()
 return p
def safe_file(n):
 guard();p=OUT/n
 assert not p.is_symlink() and p.resolve().parent==OUT.resolve()
 return p
LOCAL=('build.py','exported_checks.py','geometry_complete.py','repeat_build.py','render.py','run_auditors.py','final_verify.py','ownhelpers.py','ownership.json')
HELPERS=('ferramentas/rural_livestock_loading_ramp/geometry.py','ferramentas/fuel_station/validate.py','ferramentas/neighborhood_garage_row/audit_export.py','ferramentas/ground_solar_panel_array/qa_convex_coverage.py','ferramentas/industrial_pipe_rack/geometry.py')
AUDITORS=('ferramentas/forest_lookout_tower/validate.py','ferramentas/timber_mine_entrance/normal_audit.py','ferramentas/structure_completion_batch/tangent_check.py')
EXE=Path('C:/Program Files/Mixar/mixar.exe')
def all_dependencies():return [SOURCE/n for n in LOCAL]+[ROOT/n for n in HELPERS+AUDITORS]+[EXE]
def nominal_meshes():
 out={}
 def mesh(n,v,f):out[n]=np.array([[v[q[0]],v[q[i]],v[q[i+1]]] for q in f for i in range(1,len(q)-1)],float)
 def box(n,x0,x1,y0,y1,z0,z1):
  v=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
  mesh(n,v,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
 box('ground_plinth',-.675,.675,-1.25,1.25,0,.12)
 box('stepped_base',-.55,.55,-1.13,.88,.12,.27)
 box('solid_backing_core',-.43,.43,-1.02,.78,.27,.78)
 for sign,tag in [(-1,'left'),(1,'right')]:
  x0,x1=sorted([sign*.43,sign*.48])
  box(tag+'_lower',x0,x1,-1.02,.78,.27,.37)
  box(tag+'_upper',x0,x1,-1.02,.78,.68,.78)
  box(tag+'_front',x0,x1,-1.02,-.87,.37,.68)
  box(tag+'_rear',x0,x1,.63,.78,.37,.68)
 box('end_lower',-.48,.48,-1.07,-1.02,.27,.37)
 box('end_upper',-.48,.48,-1.07,-1.02,.68,.78)
 box('end_left',-.48,-.33,-1.07,-1.02,.37,.68)
 box('end_right',.33,.48,-1.07,-1.02,.37,.68)
 v=[]
 for x,y0,y1,z in [(.49,-1.08,.84,.78),(.55,-1.14,.90,.84),(.55,-1.14,.90,.90),(.49,-1.08,.84,.96)]:v.extend([(-x,y0,z),(x,y0,z),(x,y1,z),(-x,y1,z)])
 f=[(3,2,1,0),(12,13,14,15)]+[(4*k+i,4*k+(i+1)%4,4*(k+1)+(i+1)%4,4*(k+1)+i) for k in range(3) for i in range(4)]
 mesh('single_beveled_lid',v,f)
 box('plain_headstone',-.44,.44,.96,1.12,.12,1.55)
 return out
