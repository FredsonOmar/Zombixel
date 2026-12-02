"""Rebuild staging only: geometry, raw audit, guarded correction, final audit."""
import subprocess, sys
from pathlib import Path
R=Path(__file__).resolve().parents[2]
def run(args,allowed=(0,)):
 r=subprocess.run(args,cwd=R)
 if r.returncode not in allowed: raise SystemExit(r.returncode)
run(['C:/Program Files/Mixar/mixar.exe','-b','--factory-startup','--threads','4','--python-exit-code','5','--python',str(R/'ferramentas/plaza_clock_tower/build.py')])
run([sys.executable,str(R/'ferramentas/roadside_return_point/audit.py'),str(R/'output/plaza-clock-tower/candidate.glb'),'--report',str(R/'output/plaza-clock-tower/raw-audit.json')],(0,1))
run([sys.executable,str(R/'ferramentas/plaza_clock_tower/fix_tangents.py')])
run([sys.executable,str(R/'ferramentas/roadside_return_point/audit.py'),str(R/'output/plaza-clock-tower/corrected.glb'),'--report',str(R/'output/plaza-clock-tower/corrected-audit.json')])
