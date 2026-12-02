"""Independent nominal artistic contract and isolated staging guards."""
from pathlib import Path
import hashlib,json
import numpy as np
ROOT=Path('C:/Projects/jogo godot 2');OUT=ROOT/'output/elevated-irrigation-flume';SOURCE=ROOT/'ferramentas/elevated_irrigation_flume'
EXE=Path('C:/Program Files/Mixar/mixar.exe')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def guard():
 p=SOURCE/'ownership.json';d=json.loads(p.read_text(encoding='utf8'))
 assert d['id']=='elevated_irrigation_flume' and d['owner']=='fountain-follow-on-irrigation-flume'
 assert not OUT.is_symlink() and OUT.resolve().parent==(ROOT/'output').resolve()
 return p
def safe_file(n):
 guard();p=OUT/n
 assert not p.is_symlink() and p.resolve().parent==OUT.resolve()
 return p
LOCAL=('build.py','exported_checks.py','geometry_complete.py','repeat_build.py','render.py','run_auditors.py','final_verify.py','ownhelpers.py','ownership.json')
HELPERS=('ferramentas/rural_livestock_loading_ramp/geometry.py','ferramentas/fuel_station/validate.py','ferramentas/neighborhood_garage_row/audit_export.py','ferramentas/ground_solar_panel_array/qa_convex_coverage.py','ferramentas/industrial_pipe_rack/geometry.py')
AUDITORS=('ferramentas/forest_lookout_tower/validate.py','ferramentas/timber_mine_entrance/normal_audit.py','ferramentas/structure_completion_batch/tangent_check.py')
def all_dependencies():return [SOURCE/n for n in LOCAL]+[ROOT/n for n in HELPERS+AUDITORS]+[EXE]
def nominal_bounds():
 out={}
 for i,x in enumerate((-1.9,0,1.9)):
  out[f'foundation_{i}']=(x-.275,x+.275,-.75,.75,0,.18)
  for tag,y in [('left',-.43),('right',.43)]:out[f'pier_{i}_{tag}']=(x-.15,x+.15,y-.13,y+.13,.18,1.28)
  out[f'crosshead_{i}']=(x-.23,x+.23,-.65,.65,1.28,1.5)
 out['channel_floor']=(-2.5,2.5,-.65,.65,1.5,1.7)
 out['wall_left']=(-2.5,2.5,-.65,-.49,1.7,2.2)
 out['wall_right']=(-2.5,2.5,.49,.65,1.7,2.2)
 return out
def box_triangles(b):
 x0,x1,y0,y1,z0,z1=b
 v=np.array([(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)])
 f=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
 return np.array([[v[q[0]],v[q[i]],v[q[i+1]]] for q in f for i in (1,2)])
def nominal_meshes():return {n:box_triangles(b) for n,b in nominal_bounds().items()}
