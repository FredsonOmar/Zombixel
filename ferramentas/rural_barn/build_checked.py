"""One explicit build chain: raw export -> proven correction -> final audits.

Run with ordinary Python. Raw Mixar output must never replace the delivered GLB.
Publishing requires separately verified current-hash renders and browser checks.
"""
import hashlib
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
MIXAR=Path('C:/Program Files/Mixar/mixar.exe')


def main():
    if not MIXAR.is_file():
        raise FileNotFoundError(MIXAR)
    subprocess.run([str(MIXAR),'-b','--factory-startup','-t','4','--python-exit-code','5','--python',str(ROOT/'ferramentas/rural_barn/build.py')],cwd=ROOT,check=True)
    subprocess.run([sys.executable,str(ROOT/'ferramentas/rural_barn/correct_tangents.py')],cwd=ROOT,check=True)
    subprocess.run([sys.executable,str(ROOT/'ferramentas/rural_barn/validate.py')],cwd=ROOT,check=True)
    subprocess.run([sys.executable,str(ROOT/'ferramentas/rural_barn/test_frame_contacts.py')],cwd=ROOT,check=True)
    path=ROOT/'output/rural-barn/candidate.glb'
    print('VALIDATED CANDIDATE',hashlib.sha256(path.read_bytes()).hexdigest(),flush=True)


if __name__=='__main__':
    main()
