"""Rebuild all16 shelter exports twice in fresh bounded Mixar processes."""
from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys,re
R=Path(__file__).resolve().parents[3];T=Path(__file__).resolve().parent;O=R/'output/structure-completion-batch/shelter';A=R/'assets/environment_3d/structure_completion_batch/shelter'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def main():
 assert json.loads((T.parent/'ownership.json').read_text())['owner']=='hospital-entrance-nursing-treatment-sequence'
 scope=json.loads((T.parent/'manifest.json').read_text());paths={}
 for item in scope['items']:
  if item['group']!='shelter':continue
  sub='fence' if item['id']=='rural_timber_fence' else 'barricades' if 'barricade' in item['id'] else 'furniture'
  for state in item['states']:paths[item['id']+'_'+state]=A/sub/(item['id']+'_'+state+'.glb')
 snap=O/'before-parent-final';snap.mkdir(exist_ok=True)
 for p in paths.values():
  target=snap/p.name
  if not target.exists():shutil.copy2(p,target);assert sha(p)==sha(target)
 jobs=[('furniture/produce.py',[])]+[('fence/build.py',[s]) for s in ('straight','corner','gate_closed','damaged')]+[('barricades/build.py',[f,s]) for f in ('door_barricade','window_barricade') for s in ('stage_1','stage_2','stage_3','broken')]
 rounds=[]
 for iteration in (1,2):
  for index,(script,args) in enumerate(jobs):
   log=O/f'repeat-{iteration}-{index}.log'
   if log.exists():
    exported=re.findall(r'EXPORTED (.+?) ([0-9a-f]{64})',log.read_text(encoding='utf-8',errors='replace'))
    expected_count=4 if script.startswith('furniture') else 1
    if len(exported)==expected_count and all(Path(p).is_file() and sha(Path(p))==h for p,h in exported):
     print('REUSE_FINISHED_BUILD',iteration,index,flush=True);continue
   with log.open('w',encoding='utf-8') as stream:
    cmd=['C:/Program Files/Mixar/mixar.exe','-b','-t','2','--factory-startup','--python-exit-code','5','--python',str(T/script)]
    if args:cmd+=['--']+args
    p=subprocess.run(cmd,cwd=R,env=dict(os.environ,STRUCTURE_SKIP_RENDER='1'),stdout=stream,stderr=subprocess.STDOUT,timeout=120)
   if p.returncode:raise RuntimeError('Build failed: '+str(log))
  rounds.append({'iteration':iteration,'hashes':{name:sha(p) for name,p in paths.items()}})
  (O/'repeat-progress.json').write_text(json.dumps(rounds,indent=2))
 bad=[name for name in paths if rounds[0]['hashes'][name]!=rounds[1]['hashes'][name]]
 result={'passed':not bad,'artifacts':len(paths),'rounds':rounds,'mismatches':bad}
 (O/'determinism.json').write_text(json.dumps(result,indent=2));print(json.dumps({'passed':not bad,'artifacts':len(paths),'mismatches':bad}));return bool(bad)

if __name__=='__main__':sys.exit(main())
