"""Fresh paired builds, dependency snapshots, audit and reimported Mixar renders."""
import hashlib,json,subprocess,sys
from pathlib import Path
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parents[2]; H=Path(__file__).resolve().parent; O=R/'output/industrial-wall-ladder/producer'; RUN=O/'runs/repeatability-01'
DEPS=[H/'build.py',H/'ownership.json',R/'ferramentas/workshop_service_batch/build.py',R/'ferramentas/build_ak47_classic.py']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def snap():return {p.relative_to(R).as_posix():sha(p) for p in DEPS}
def call(name,cmd):
 p=subprocess.run([str(x) for x in cmd],cwd=R,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf8',errors='replace');(RUN/(name+'.log')).write_text(p.stdout,encoding='utf8');return {'cmd':[str(x) for x in cmd],'exit_code':p.returncode,'log_sha256':sha(RUN/(name+'.log'))}
def main():
 claim=json.loads((H/'ownership.json').read_text(encoding='utf8'))
 if (claim.get('asset_id'),claim.get('owner'))!=('industrial_wall_ladder','workshop-shed-continuous-wall-ladder'):raise ValueError('owner')
 targets=[O/'builds/rebuild-a',O/'builds/rebuild-b',O/'audits/rebuild-a.json',O/'renders/rebuild-a',RUN]
 if any(p.exists() for p in targets):raise FileExistsError('one or more immutable destinations exist')
 RUN.mkdir(parents=True); result={'snapshots':[snap()],'commands':{}}
 def save():
  with (RUN/'receipt.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2,allow_nan=False)
 try:
  for n in ('a','b'):
   x=call('build-'+n,[sys.executable,'-B',H/'build.py',O/('builds/rebuild-'+n)]);result['commands']['build-'+n]=x;result['snapshots'].append(snap())
   if x['exit_code']:raise RuntimeError('build failed')
  models=[O/('builds/rebuild-'+n+'/escada_vertical.glb') for n in ('a','b')]; result['models']={str(m):sha(m) for m in models}
  if len(set(result['models'].values()))!=1 or any(s!=result['snapshots'][0] for s in result['snapshots']):raise RuntimeError('rebuild/dependency mismatch')
  x=call('audit',[sys.executable,'-B',H/'audit.py',models[0],targets[2]]);result['commands']['audit']=x
  if x['exit_code']:raise RuntimeError('audit failed')
  audit=json.loads(targets[2].read_text());result['audit']={'path':str(targets[2]),'sha256':sha(targets[2]),'passed':audit['passed']}
  cmd=[Path('C:/Program Files/Mixar/mixar.exe'),'-b','--factory-startup','--python-exit-code','5','--python',H/'render_staging.py','--','--model',models[0],'--out',targets[3], '--hero-eye','4','-6','3.2','--hero-target','0','0','1.5','--hero-scale','4.4','--reverse-eye','-4','6','3.2','--reverse-target','0','0','1.5','--reverse-scale','4.4','--detail-eye','1.1','-1.8','1.1','--detail-target','-.25','-.1','.58','--detail-scale','1.05']
  x=call('render',cmd);result['commands']['render']=x
  if x['exit_code']:raise RuntimeError('render failed')
  result['render_manifest']={'path':str(targets[3]/'manifest.json'),'sha256':sha(targets[3]/'manifest.json')};result['passed']=True
 except Exception as e:result['passed']=False;result['error']=str(e)
 save();print(json.dumps(result,indent=2));return 0 if result['passed'] else 1
if __name__=='__main__':sys.exit(main())
