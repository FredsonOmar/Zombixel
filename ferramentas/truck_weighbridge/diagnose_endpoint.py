"""Bounded read-only diagnosis of owned Edge endpoint freshness."""
from pathlib import Path
import os,subprocess,time,json,urllib.request
import psutil
ROOT=Path('C:/Projects/jogo godot 2');OUT=ROOT/'output/truck-weighbridge/viewer'
file=OUT/'browser-profile/DevToolsActivePort';state=OUT/'review-session.json'
def snapshot():
    if not file.exists():return None
    s=file.stat();return {'inode':s.st_ino,'mtime_ns':s.st_mtime_ns,'contents':file.read_text()}
def owned():
    rows=[]
    for p in psutil.process_iter(['pid','name','cmdline']):
        args=p.info['cmdline'] or []
        if '-c' in args:continue
        if any('--user-data-dir=' in a and 'truck-weighbridge' in a for a in args):
            rows.append({'pid':p.pid,'name':p.info['name'],'created':p.create_time(),'ports':[c.laddr.port for c in p.net_connections('tcp') if c.status=='LISTEN']})
    return rows
report={'before':snapshot(),'before_owned':owned()};assert not report['before_owned']
env=os.environ.copy();env['G19_REVIEW_QA']='1';start=time.time()
child=subprocess.Popen(['C:/Windows/System32/cscript.exe','//nologo',str(ROOT/'Abrir modelo Balanca rodoviaria.vbs')],cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
record=None
try:
    deadline=time.monotonic()+25
    while time.monotonic()<deadline:
        if state.exists():
            s=json.loads(state.read_text())
            if s.get('opened_at',0)>=start and s.get('browser_pid'):record=s;break
        time.sleep(.2)
    assert record,'No new session'
    rows=[]
    for i in range(8):
        now=snapshot();info={'endpoint':now,'owned':owned()}
        if now:
            port=now['contents'].splitlines()[0]
            try:
                with urllib.request.urlopen('http://127.0.0.1:'+port+'/json/version',timeout=1) as f:
                    response=json.load(f);info['live_browser_ws']=response.get('webSocketDebuggerUrl')
            except Exception as e:info['connection_error']=str(e)
        rows.append(info);time.sleep(.5)
    report['observations']=rows
finally:
    if record:
        subprocess.run(['C:/Windows/System32/taskkill.exe','/PID',str(record['browser_pid']),'/F','/T'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    child.wait(timeout=15)
    report['closed_state']=json.loads(state.read_text());report['after_owned']=owned()
    (OUT/'endpoint-diagnostic.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
print(json.dumps(report,indent=2))
