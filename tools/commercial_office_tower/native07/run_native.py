"""One finite central-byte-lock native attempt; preserve foreign viewers and STOP."""
from pathlib import Path
import argparse,datetime,hashlib,importlib.util,json,os,re,subprocess,sys,time
import psutil
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/commercial-office-tower/revision-07';PROJECT=OUT/'godot-inspection'
ENGINE=Path('C:/Program Files (x86)/Steam/steamapps/common/Godot Engine/godot.windows.opt.tools.64.exe')
def load(p):
    s=importlib.util.spec_from_file_location('central_lock07',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def main():
    p=argparse.ArgumentParser();p.add_argument('attempt');p.add_argument('--inherit');a=p.parse_args();dest=OUT/a.attempt;dest.mkdir(exist_ok=False)
    deadline=time.monotonic()+420
    if a.inherit:
        previous=json.loads((OUT/a.inherit/'state.json').read_text(encoding='utf8'))
        assert previous['phase']=='blocked' and previous['engine_launches']==[]
        deadline=previous['deadline_monotonic']
    state={'phase':'prepared','controller_pid':os.getpid(),'controller_created':psutil.Process().create_time(),'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'deadline_monotonic':deadline,'engine_launches':[],'foreign_viewers':[],'stop_modified':False}
    def save():
        temp=dest/'state.tmp';temp.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf8');os.replace(temp,dest/'state.json')
    def verify_sources():
        contract=json.loads((OUT/'contract.json').read_text(encoding='utf8'))
        for path,h in contract['protected'].items():assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==h,path
    def foreign_automation():
        blocked=[]
        for proc in psutil.process_iter(['name','cmdline','create_time']):
            name=(proc.info['name'] or '').lower();args=proc.info['cmdline'] or []
            if not name.startswith('godot'):continue
            paths=[x.replace(chr(92),'/') for x in args]
            if str(PROJECT).replace(chr(92),'/') in paths:continue
            # Existing unrelated read-only view identified by its exact project and scene,
            # not a parallel test/controller. Preserve it and record it; no benchmark here.
            if 'C:/Projects/jogo godot 2/output/glass-soft-reflections31/candidate' in paths and 'res://inspection.tscn' in args:
                state['foreign_viewers'].append({'pid':proc.pid,'created':proc.info['create_time'],'project':'glass-soft-reflections31/candidate','role':'existing read-only user inspection, not this test; preserved'})
            else:blocked.append({'pid':proc.pid,'created':proc.info['create_time'],'name':name})
        return blocked
    if a.inherit:state['inherited_attempt']=a.inherit
    save();verify_sources()
    lockmod=load(Path('C:/Projects/regression-automation/automation.py'))
    if a.inherit:
        native=load(ROOT/'output/validation/residential-quality/queued_byte_lock.py')
        class QueuedLock:
            def __init__(self,path):self.lock=native.NativeByteLock(path);self.acquired=False
            def __enter__(self):
                state['phase']='awaiting_existing_regression';save()
                self.acquired=self.lock.acquire(deadline-75);return self
            def __exit__(self,*args):self.lock.close()
        lockmod.ProcessLock=QueuedLock
    child=None
    try:
        with lockmod.ProcessLock(Path('C:/Projects/regression-automation/state/execution.lock')) as lock:
            if not lock.acquired:
                state.update(phase='blocked',reason='Central native executor occupied; zero launches');save();return 2
            blocked=foreign_automation()
            if blocked:
                state.update(phase='blocked',reason='Foreign native automation/unknown Godot process',foreign=blocked);save();return 2
            state['phase']='admitted';save()
            for label,args in [('version',['--version']),('import',['--headless','--path',str(PROJECT),'--editor','--import']),('parse',['--headless','--path',str(PROJECT),'--script','res://inspection.gd','--check-only']),('graphics',['--path',str(PROJECT),'--audio-driver','Dummy','--resolution','1280x900','--position','0,0','--', '--out='+str(dest)])]:
                verify_sources();assert not foreign_automation()
                timeout=min(180 if label!='graphics' else 200,deadline-time.monotonic()-15);assert timeout>10
                log=dest/(label+'.log');env=dict(os.environ,PYTHONUTF8='1')
                with log.open('xb') as stream:
                    child=subprocess.Popen([str(ENGINE)]+args,cwd=PROJECT,env=env,stdout=stream,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL)
                    record={'stage':label,'pid':child.pid,'created':psutil.Process(child.pid).create_time(),'command':[str(ENGINE)]+args};state['engine_launches'].append(record);state['phase']=label;save()
                    try:code=child.wait(timeout=timeout)
                    except subprocess.TimeoutExpired:
                        child.kill();child.wait(15);raise TimeoutError(label)
                    record['exit']=code;save()
                text=log.read_text(encoding='utf8',errors='replace')
                if code!=0 or any(x in text for x in ['SCRIPT ERROR','Parse Error','Shader compilation failed','ERROR:']):raise RuntimeError(label+' failed; see '+str(log))
                if label=='graphics':
                    report=json.loads((dest/'native-report.json').read_text(encoding='utf8'));assert report['failures']==0 and report['count']==len(report['checks'])>0;assert f"COMMERCIAL NATIVE CHECKS {report['count']} failures=0" in text
                child=None
            verify_sources();state['phase']='passed';save();return 0
    except Exception as exc:
        state.update(phase='failed',error=str(exc));save();raise
    finally:
        if child is not None and child.poll() is None:child.kill();child.wait(15)
        state['owned_child_remaining']=False;state['finished_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();save()
if __name__=='__main__':raise SystemExit(main())
