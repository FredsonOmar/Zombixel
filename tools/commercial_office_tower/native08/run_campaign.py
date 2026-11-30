"""Run the existing project regression once, coordinated; never change its criteria."""
from pathlib import Path
import datetime,importlib.util,json,os,subprocess,sys,time
import psutil
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/commercial-office-tower/revision-08'
def main():
    target=OUT/'campaign-regression';target.mkdir(exist_ok=False)
    s=importlib.util.spec_from_file_location('regression_native08_lock',ROOT/'output/validation/residential-quality/queued_byte_lock.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
    lock=m.NativeByteLock('C:/Projects/regression-automation/state/execution.lock');record={'phase':'waiting_lock','started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_pid':os.getpid(),'campaign_sources_edited':False}
    def save():
        p=target/'state.tmp';p.write_text(json.dumps(record,indent=2),encoding='utf8');os.replace(p,target/'state.json')
    save()
    try:
        if not lock.acquire(time.monotonic()+120):raise RuntimeError('Native executor busy; no campaign launch')
        for p in psutil.process_iter(['name','cmdline']):
            if not (p.info['name'] or '').lower().startswith('godot'):continue
            args=[a.replace(chr(92),'/') for a in p.info['cmdline'] or []]
            if 'C:/Projects/jogo godot 2/output/smooth-frame-junction34/candidate' in args and 'res://inspection.tscn' in args and '--headless' not in args:continue
            raise RuntimeError('Foreign native workload present; not interrupted: '+str(p.pid))
        command=[sys.executable,str(ROOT/'.regression/run.py'),'--godot','C:/Program Files (x86)/Steam/steamapps/common/Godot Engine/godot.windows.opt.tools.64.exe']
        with (target/'runner.log').open('xb') as log:
            p=subprocess.Popen(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,env=dict(os.environ,PYTHONUTF8='1'))
            record.update(phase='running',pid=p.pid,created=psutil.Process(p.pid).create_time(),command=command);save()
            try:record['exit']=p.wait(1500)
            except subprocess.TimeoutExpired:
                parent=psutil.Process(p.pid);assert parent.create_time()==record['created']
                children=parent.children(recursive=True)
                for c in reversed(children):
                    try:c.terminate()
                    except psutil.NoSuchProcess:pass
                p.kill();p.wait(15);record.update(phase='timeout',reason='Bounded 1500s expired; only own runner tree ended');save();return 2
        text=(target/'runner.log').read_text(encoding='utf8',errors='replace')
        marker='relatório: '
        if marker in text:
            path=Path(text.rsplit(marker,1)[1].strip().splitlines()[0]);record['summary']=str(path)
            summary=json.loads(path.read_text(encoding='utf8'));record.update(status=summary['status'],verificacoes_gameplay=summary.get('verificacoes_gameplay'),verificacoes_recursos=summary.get('verificacoes_recursos'))
        record['phase']='finished';save();print(json.dumps(record),flush=True);return record['exit']
    except Exception as e:record.update(phase='blocked',reason=str(e));save();raise
    finally:
        lock.close();record.update(lock_released=True,finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat());save()
if __name__=='__main__':raise SystemExit(main())
