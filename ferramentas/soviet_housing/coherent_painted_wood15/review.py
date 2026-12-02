"""Bounded raw-log native review of the frozen14 baseline and candidate15."""
from pathlib import Path
import json,subprocess,os,sys
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/coherent-painted-wood15'
TOOLS=ROOT/'ferramentas/soviet_housing/coherent_painted_wood15'
ENGINE='C:/Projects/_ferramentas/Godot_v4.7.2-stable_win64.exe'
def run(label,args,env=None,marker=None,timeout=240):
    p=UNIT/(label+'.log');assert not p.exists()
    with p.open('x',encoding='utf-8') as f:r=subprocess.run(args,env=env,stdout=f,stderr=subprocess.STDOUT,timeout=timeout)
    text=p.read_text(encoding='utf-8',errors='replace');print(label,r.returncode,flush=True)
    assert r.returncode==0 and all(k not in text for k in ['ERROR:','SCRIPT ERROR','Parse Error']),(label,text[-2000:])
    if marker:assert marker in text,(label,text[-2000:])
def main():
    claim=json.loads((UNIT/'claim.json').read_text())
    run('prepare',[sys.executable,str(TOOLS/'prepare.py')],marker='COHERENT15_INSPECTION_READY')
    run('import',[ENGINE,'--headless','--path',str(UNIT/'inspecao'),'--log-file',str(UNIT/'import-engine.log'),'--editor','--import','--quit'])
    for label,project in [('baseline14',Path(claim['source_viewer'])),('candidate15',UNIT/'inspecao')]:
        out=UNIT/label;out.mkdir();env=os.environ.copy();env['WOOD15_OUTPUT']=str(out)
        run(label,[ENGINE,'--path',str(project),'--resolution','1000x1000','--position','0,0','--log-file',str(out/'engine.log'),'--script',str(TOOLS/'capture.gd')],env,'COHERENT15_CAPTURES_COMPLETE',timeout=120)
    print('COHERENT15_REVIEW_READY')
if __name__=='__main__':main()
