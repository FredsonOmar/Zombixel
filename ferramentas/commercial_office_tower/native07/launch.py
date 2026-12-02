"""Open only the separately validated Godot inspection; never the campaign."""
from pathlib import Path
import hashlib,json,os,subprocess,time
import psutil
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/commercial-office-tower/revision-07';PROJECT=OUT/'godot-inspection'
ENGINE=Path('C:/Program Files (x86)/Steam/steamapps/common/Godot Engine/godot.windows.opt.tools.64.exe')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    pin=json.loads((OUT/'viewer-pin.json').read_text(encoding='utf8'))
    for name,h in pin['source_files'].items():
        if sha(PROJECT/name)!=h:raise ValueError('Inspection changed after verification: '+name)
    if not (PROJECT/'.godot').is_dir():raise RuntimeError('Imported Godot cache missing; use the native validation before viewing')
    for proc in psutil.process_iter(['name','cmdline']):
        if 'godot' in (proc.info['name'] or '').lower() and str(PROJECT) in (proc.info['cmdline'] or []):raise RuntimeError('This isolated inspection is already open')
    sessions=OUT/'viewer-sessions';sessions.mkdir(exist_ok=True);session=sessions/str(time.time_ns());session.mkdir()
    record={'project':str(PROJECT),'model_sha256':pin['source_files']['model.glb'],'supervisor_pid':os.getpid(),'supervisor_created':psutil.Process().create_time(),'opened_at':time.time(),'session':str(session)}
    def save():
        temp=OUT/'viewer-session.tmp';temp.write_text(json.dumps(record,indent=2),encoding='utf8');os.replace(temp,OUT/'viewer-session.json')
    with (session/'runtime.log').open('xb') as log:
        process=subprocess.Popen([str(ENGINE),'--path',str(PROJECT),'--resolution','1280x900','--position','0,0'],cwd=PROJECT,stdout=log,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL)
        record.update(pid=process.pid,created=psutil.Process(process.pid).create_time());save()
        record['exit']=process.wait()
    record['closed_at']=time.time();save()
    text=(session/'runtime.log').read_text(encoding='utf8',errors='replace')
    if record['exit']!=0 or any(t in text for t in ['SCRIPT ERROR','ERROR:','Parse Error']):raise RuntimeError('Godot inspection failed; see '+str(session/'runtime.log'))
if __name__=='__main__':
    try:main()
    except Exception:
        import traceback
        (OUT/'launcher-error.txt').write_text(traceback.format_exc(),encoding='utf8');raise
