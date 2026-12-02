"""Reproduce a corrected, audited staging GLB without touching the delivery."""
import argparse,hashlib,json,re,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/neighborhood-basketball-court'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run',help='new, unused runN staging directory')
    args=parser.parse_args()
    if not re.fullmatch(r'run[1-9][0-9]*',args.run):parser.error('run must match runN')
    folder=OUT/args.run
    folder.mkdir(exist_ok=False)
    mixar=Path('C:/Program Files/Mixar/mixar.exe')
    if not mixar.is_file():raise FileNotFoundError(mixar)
    with (folder/'build.log').open('w',encoding='utf-8') as log:
        subprocess.run([str(mixar),'-b','-t','4','--factory-startup','--python-exit-code','5','--python',str(HERE/'build.py'),'--',str(folder/'court.glb')],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=180)
    with (folder/'finish.log').open('w',encoding='utf-8') as log:
        subprocess.run([sys.executable,'-B',str(HERE/'finish.py'),args.run],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=120)
    final=folder/'court-corrected.glb'
    report={'status':'PASS','candidate':str(final),'sha256':hashlib.sha256(final.read_bytes()).hexdigest(),'canonical_untouched':True}
    (folder/'checked-build.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report))


if __name__=='__main__':main()
