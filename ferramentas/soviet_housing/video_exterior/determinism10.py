"""Rebuild review-10 separately and record byte determinism and preservation."""
import os, sys, json, hashlib, subprocess, datetime
from pathlib import Path
R=Path(__file__).resolve().parents[3]
O=R/'output/soviet-housing-video-exterior/review-10'
B=O/'baseline-review09'
D=O/'determinism-rebuild10'
N=['bloco_baixo_video_conservado.glb','bloco_baixo_video_envelhecido.glb']
def sha(p):
    p=Path(p)
    if not p.is_file(): return None
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''): h.update(b)
    return h.hexdigest()
snapshot=json.loads((B/'snapshot.json').read_text(encoding='utf-8'))
protected=json.loads((O.parent/'protected-before.json').read_text(encoding='utf-8'))
paths={str(R/k):v['sha256'] for k,v in snapshot.items()}
paths.update(protected)
paths.update({str(O/'candidate'/n):sha(O/'candidate'/n) for n in N})
paths[str(R/'ferramentas/soviet_housing/video_exterior/build.py')]=sha(R/'ferramentas/soviet_housing/video_exterior/build.py')
before={p:sha(p) for p in paths}
if D.exists(): raise SystemExit('rebuild target exists; refusing overwrite')
env=os.environ.copy();env['HOUSING10_OUT']=str(D);env['PYTHONDONTWRITEBYTECODE']='1'
proc=subprocess.run([sys.executable,'-B',str(R/'ferramentas/soviet_housing/video_exterior/build.py')],cwd=R,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace')
(O/'determinism-rebuild10.log').write_text('exit_code: '+str(proc.returncode)+'\nstdout:\n'+proc.stdout+'\nstderr:\n'+proc.stderr,encoding='utf-8')
after={p:sha(p) for p in paths}
models={n:{'candidate':str(O/'candidate'/n),'candidate_before_sha256':before[str(O/'candidate'/n)],'candidate_after_sha256':after[str(O/'candidate'/n)],'rebuilt':str(D/n),'rebuilt_sha256':sha(D/n)} for n in N}
for x in models.values(): x['identical']=bool(x['candidate_before_sha256'] and x['candidate_before_sha256']==x['candidate_after_sha256']==x['rebuilt_sha256'])
entries=[]
for rel,v in snapshot.items():
    path=str(R/rel); expected=v['sha256']; current=after[path]
    entries.append({'path':rel,'baseline_sha256':expected,'snapshot_sha256':sha(v['snapshot']),'before_sha256':before[path],'after_sha256':current,'baseline_match':current==expected,'snapshot_valid':sha(v['snapshot'])==expected,'unchanged_during_rebuild':before[path]==current})
protected_rows=[{'path':p,'baseline_sha256':h,'before_sha256':before[p],'after_sha256':after[p],'baseline_match':after[p]==h,'unchanged_during_rebuild':before[p]==after[p]} for p,h in protected.items()]
report={'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'builder':str(R/'ferramentas/soviet_housing/video_exterior/build.py'),'output_variable':'HOUSING10_OUT','fresh_process':True,'exit_code':proc.returncode,'identical':proc.returncode==0 and all(x['identical'] for x in models.values()),'models':models,'baseline_snapshot_count':len(entries),'snapshot_all_valid':all(e['snapshot_valid'] for e in entries),'baseline_current_differences':[e for e in entries if not e['baseline_match']],'baseline_entries':entries,'protected_count':len(protected_rows),'protected_all_match':all(e['baseline_match'] for e in protected_rows),'protected_entries':protected_rows,'all_observed_unchanged_during_rebuild':all(before[p]==after[p] for p in paths),'limitations':['baseline source changes may be intentional for review-10; comparisons do not establish authorization','pre/post hashes cannot prove absence of transient writes','determinism is a single fresh rebuild in the current environment']}
(O/'determinism-preservation10.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
print(json.dumps({k:report[k] for k in ('exit_code','identical','models','baseline_snapshot_count','snapshot_all_valid','baseline_current_differences','protected_count','protected_all_match','all_observed_unchanged_during_rebuild')},indent=2,ensure_ascii=False))
if not report['identical'] or not report['protected_all_match'] or not report['snapshot_all_valid'] or not report['all_observed_unchanged_during_rebuild']: sys.exit(1)
