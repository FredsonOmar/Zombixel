"""One-time adaptation from immutable guard helpers; asserts exact anchors."""
from pathlib import Path
R=Path(__file__).resolve().parents[2]; H=Path(__file__).resolve().parent
s=(R/'ferramentas/industrial_u_guard/audit.py').read_text(encoding='utf8')
start=s.index('EXPECTED={}');end=s.index('def bounds(t):')
s=s[:start]+'''EXPECTED={'Base':((-.75,.75),(0,.12),(-.3,.5)), 'Painel':((-.6,.6),(.12,3.1),(-.18,0))}
for i,x in enumerate([(-.28,-.22),(.22,.28)]):
 EXPECTED[f'Montante_{i}']=(x,(.2,2.95),(.22,.28))
 for j,y in enumerate((.55,2.65)): EXPECTED[f'Afastador_{i}_{j}']=(x,(y,y+.06),(0,.22))
for i in range(8): EXPECTED[f'Degrau_{i}']=((-.22,.22),(.4+.3*i,.44+.3*i),(.22,.28))
JOINTS=[('Base','Painel',1)]+[('Painel',f'Afastador_{i}_{j}',2) for i in range(2) for j in range(2)]+[(f'Afastador_{i}_{j}',f'Montante_{i}',2) for i in range(2) for j in range(2)]+[(f'Montante_{j}',f'Degrau_{i}',0) for i in range(8) for j in range(2)]
OPENING=np.array([[0,0],[0,0],[0,0]])
def opening(objects): return {}
''' + s[end:]
s=s.replace("for i in range(2):\n  if f'Sapata_{i}' not in boxes or abs(boxes[f'Sapata_{i}'][0][1])>EPS:errors.append('datum Sapata_'+str(i))", "if 'Base' not in boxes or abs(boxes['Base'][0][1])>EPS:errors.append('datum Base')")
s=s.replace("output/industrial-u-guard/audits","output/industrial-wall-ladder/producer/audits")
s=s.replace('o["Sapata_0"]','o["Base"]')
a=s.index(' # Insert a real closed box in memory');b=s.index(' if sample:',a);s=s[:a]+s[b:]
s=s.replace("'Opening checks positive-volume overlap against the declared prism using bounding boxes; exact for independently validated complete axis-aligned boxes, conservative otherwise.',", "'Clearance is verified by pairwise box intersection; no arbitrary opening prism.',")
s=s.replace("'opening_prism':OPENING.tolist(),'opening_hits':opening(objects),", "")
(H/'audit.py').write_text(s,encoding='utf8')
s=(R/'ferramentas/industrial_u_guard/render_staging.py').read_text(encoding='utf8').replace('industrial-u-guard','industrial-wall-ladder/producer').replace('industrial_u_guard','industrial_wall_ladder').replace('workshop-shed-continuous-u-guard','workshop-shed-continuous-wall-ladder')
(H/'render_staging.py').write_text(s,encoding='utf8')
