"""Fresh separate-process Mixar builds with snapshots before/between/after."""
import json,subprocess,sys
from ownhelpers import guard,safe_file,sha,SOURCE,EXE,all_dependencies

def main():
 guard();assert not safe_file('determinism.json').exists();assert all(not safe_file(n).exists() for n in ('flume_a.glb','flume_b.glb'));deps=all_dependencies();snap=lambda:{str(p):sha(p) for p in deps}
 snapshots=[snap()];runs=[];hashes=[];error=None
 try:
  for name in ('flume_a.glb','flume_b.glb'):
   target=safe_file(name);log=safe_file('verified-'+name+'.log')
   cmd=[str(EXE),'-b','--factory-startup','--threads','4','--python-exit-code','5','--python',str(SOURCE/'build.py'),'--',name]
   p=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
   raw,_=p.communicate(timeout=180);log.write_bytes(raw);guard();assert raw and p.returncode==0
   digest=sha(target);hashes.append(digest);snapshots.append(snap())
   runs.append(dict(command=cmd,pid=p.pid,returncode=p.returncode,output=name,output_sha256=digest,output_bytes=target.stat().st_size,log=log.name,log_sha256=sha(log),log_bytes=log.stat().st_size))
   assert snapshots[0]==snapshots[-1],'Recipe changed during builds'
  assert len(runs)==2 and len({r['pid'] for r in runs})==2 and hashes[0]==hashes[1]
 except Exception as e:error=repr(e)
 passed=error is None
 receipt=dict(passed=passed,sha256=hashes[0] if hashes else None,output_sha256=hashes,snapshots=snapshots,runs=runs,error=error,limitations='Same environment, separate fresh processes. Executable and all local recipe/audit helpers hashed; bundled runtime libraries not independently inventoried.')
 safe_file('determinism.json').write_text(json.dumps(receipt,indent=2),encoding='utf8');print(json.dumps(dict(passed=passed,sha256=receipt['sha256'],error=error)));return 0 if passed else 1
if __name__=='__main__':sys.exit(main())
