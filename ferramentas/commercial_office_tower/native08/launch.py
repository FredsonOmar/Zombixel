"""Hash-pinned, isolated native08 inspection. No campaign, server or watcher."""
from pathlib import Path
import hashlib,json,os,subprocess,time
import psutil
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/commercial-office-tower/revision-08';PROJECT=OUT/'godot-inspection'
ENGINE=Path('C:/Program Files (x86)/Steam/steamapps/common/Godot Engine/godot.windows.opt.tools.64.exe')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    pin=json.loads((OUT/'viewer-pin.json').read_text(encoding='utf8'))
    for n,h in pin['source_files'].items():
        if sha(PROJECT/n)!=h:raise ValueError('Inspection changed after verification: '+n)
    if not (PROJECT/'.godot').is_dir():raise RuntimeError('Missing native import cache; revalidate before viewing')
    for p in psutil.process_iter(['name','cmdline']):
        if 'godot' in (p.info['name'] or '').lower() and str(PROJECT) in (p.info['cmdline'] or []):raise RuntimeError('This inspection is already open')
    session=OUT/'viewer-sessions'/str(time.time_ns());session.mkdir(parents=True)
    record={'project':str(PROJECT),'model_sha256':pin['source_files']['model.glb'],'supervisor_pid':os.getpid(),'supervisor_created':psutil.Process().create_time(),'opened_at':time.time(),'session':str(session)}
    def save():
        tmp=OUT/'viewer-session.tmp';tmp.write_text(json.dumps(record,indent=2),encoding='utf8');os.replace(tmp,OUT/'viewer-session.json')
    with (session/'runtime.log').open('xb') as log:
        child=subprocess.Popen([str(ENGINE),'--path',str(PROJECT),'--audio-driver','Dummy','--resolution','1280x900','--position','0,0'],cwd=PROJECT,stdout=log,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL)
        record.update(pid=child.pid,created=psutil.Process(child.pid).create_time());save();record['exit']=child.wait()
    record['closed_at']=time.time();save()
    text=(session/'runtime.log').read_text(encoding='utf8',errors='replace')
    if record['exit'] or any(x in text for x in ['SCRIPT ERROR','ERROR:','Parse Error']):raise RuntimeError('Native inspection failed: '+str(session/'runtime.log'))
if __name__=='__main__':
    try:main()
    except Exception:
        import traceback
        (OUT/'launcher-error.txt').write_text(traceback.format_exc(),encoding='utf8');raise
