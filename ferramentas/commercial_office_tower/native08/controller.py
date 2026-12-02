"""One finite exclusive native session, including a bounded parent decision phase."""
from pathlib import Path
import argparse,hashlib,json,importlib.util,datetime,os,subprocess,sys,time
import psutil
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/commercial-office-tower/revision-08';PROJECT=OUT/'godot-inspection'
ENGINE=Path('C:/Program Files (x86)/Steam/steamapps/common/Godot Engine/godot.windows.opt.tools.64.exe')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(path):
    s=importlib.util.spec_from_file_location('byte_lock08',path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--attempt',default='attempt-01');parser.add_argument('--inherit');parser.add_argument('--drain-pid',type=int);parser.add_argument('--drain-created',type=float);parser.add_argument('--qualified-probe');args=parser.parse_args()
    dest=(OUT/args.attempt).resolve();dest.relative_to(OUT);dest.mkdir(exist_ok=False);deadline=time.monotonic()+1000
    if args.inherit:
        old=json.loads((OUT/args.inherit/'state.json').read_text(encoding='utf8'))
        assert old['launches']==[] and old['lock_released']
        deadline=old['deadline_monotonic']
    if args.qualified_probe:
        prior=(OUT/args.qualified_probe).resolve();prior.relative_to(OUT)
        old=json.loads((prior/'state.json').read_text(encoding='utf8'))
        qualified=json.loads((prior/'uv-correspondence.json').read_text(encoding='utf8'))
        assert old['lock_released'] and qualified['passed'] and qualified['model_sha256']==sha(PROJECT/'model.glb')
        deadline=old['deadline_monotonic']
    state={'controller_pid':os.getpid(),'controller_created':psutil.Process().create_time(),'phase':'prepared','deadline_monotonic':deadline,'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'launches':[],'stop_modified':False}
    def save():
        t=dest/'state.tmp';t.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf8');os.replace(t,dest/'state.json')
    def guards():
        for p,h in json.loads((OUT/'contract.json').read_text(encoding='utf8'))['protected'].items():assert sha(Path(p))==h,p
        foreign=[]
        for proc in psutil.process_iter(['name','cmdline','create_time']):
            name=(proc.info['name'] or '').lower();args=proc.info['cmdline'] or [];norm=[a.replace(chr(92),'/') for a in args]
            if not name.startswith('godot'):continue
            if str(PROJECT).replace(chr(92),'/') in norm:continue
            if any(p in norm for p in ['C:/Projects/jogo godot 2/output/glass-other-balconies32/candidate','C:/Projects/jogo godot 2/output/smooth-frame-junction34/candidate']) and 'res://inspection.tscn' in args and '--headless' not in args:
                continue # unrelated persistent read-only user inspection; not a performance measurement
            foreign.append({'pid':proc.pid,'name':name,'created':proc.info['create_time']})
        assert not foreign,foreign
    def run(label,cmd,timeout):
        guards();assert time.monotonic()<deadline-15
        log=dest/(label+'.log');record={'phase':label,'command':cmd};state['phase']=label;save()
        with log.open('xb') as stream:
            p=subprocess.Popen(cmd,cwd=PROJECT,stdout=stream,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,env=dict(os.environ,PYTHONUTF8='1'))
            record.update(pid=p.pid,created=psutil.Process(p.pid).create_time());state['launches'].append(record);save()
            try:code=p.wait(min(timeout,deadline-time.monotonic()-15))
            except subprocess.TimeoutExpired:p.kill();p.wait(15);raise TimeoutError(label)
            record['exit']=code;save()
        text=log.read_text(encoding='utf8',errors='replace')
        assert code==0 and not any(s in text for s in ['SCRIPT ERROR','Parse Error','ERROR:','Shader compilation failed']),(label,code)
        return text
    save();lock=load(ROOT/'output/validation/residential-quality/queued_byte_lock.py').NativeByteLock('C:/Projects/regression-automation/state/execution.lock')
    try:
        if args.drain_pid:
            state.update(phase='draining_foreign_regression',foreign_runner_pid=args.drain_pid,foreign_runner_created=args.drain_created);save()
            try:
                foreign=psutil.Process(args.drain_pid)
                assert foreign.create_time()==args.drain_created
                assert any(a.replace(chr(92),'/').endswith('.regression/run.py') for a in foreign.cmdline())
                foreign.wait(timeout=max(0,min(300,deadline-time.monotonic()-480)))
            except psutil.NoSuchProcess:pass
            except psutil.TimeoutExpired:
                state.update(phase='blocked',reason='Foreign regression did not finish inside inherited budget; no interruption');save();return 2
        state['phase']='waiting_lock';save()
        reserve = 120 if args.qualified_probe else 360
        if not lock.acquire(min(deadline-reserve,time.monotonic()+180)):
            state.update(phase='blocked',reason='Finite native admission expired; zero own launches');save();return 2
        guards();state['phase']='admitted';save()
        if args.qualified_probe:
            state.update(phase='qualified_probe_reused',probe_sha256=sha(prior/'uv-probe.json'),qualified_probe=str(prior));save()
        else:
            run('import',[str(ENGINE),'--headless','--path',str(PROJECT),'--editor','--import'],180)
            run('probe-parse',[str(ENGINE),'--headless','--path',str(PROJECT),'--script','res://inspection.gd','--check-only'],30)
            run('uv-probe',[str(ENGINE),'--path',str(PROJECT),'--audio-driver','Dummy','--resolution','1280x900','--','--out='+str(dest)],120)
            assert (dest/'uv-probe.json').is_file()
            state.update(phase='awaiting_parent_decision',probe_sha256=sha(dest/'uv-probe.json'));save();print('UV_PROBE_READY '+str(dest/'uv-probe.json'),flush=True)
        decision_deadline=min(deadline-240,time.monotonic()+300)
        packet=OUT/'continue-native.json'
        while not packet.exists() and time.monotonic()<decision_deadline:time.sleep(.2)
        if not packet.exists():state.update(phase='decision_expired');save();return 2
        plan=json.loads(packet.read_text(encoding='utf8'));assert plan['probe_sha256']==state['probe_sha256']
        for p,h in plan['files'].items():Path(p).resolve().relative_to(OUT);assert sha(Path(p))==h
        for stage in plan['stages']:
            assert stage['label'].replace('-','').isalnum();cmd=stage['command'];assert cmd[0] in [str(ENGINE),sys.executable]
            run(stage['label'],cmd,stage.get('timeout',180))
        guards();state['phase']='passed';save();print('NATIVE08_COMPLETE '+str(dest/'state.json'),flush=True);return 0
    except BaseException as exc:
        state.update(phase='failed',error=str(exc));save();raise
    finally:
        lock.close();state['lock_released']=True;state['finished_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();save()
if __name__=='__main__':raise SystemExit(main())
