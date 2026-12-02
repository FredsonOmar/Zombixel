"""Diagnose the second real launch while acceptance owns it; no retry."""
from pathlib import Path
import subprocess,time,json
import psutil
ROOT=Path('C:/Projects/jogo godot 2');OUT=ROOT/'output/truck-weighbridge'
p=subprocess.Popen(['node',str(ROOT/'ferramentas/truck_weighbridge/verify_browser.cjs')],cwd=ROOT,stdout=(OUT/'browser-diagnosed-attempt.log').open('wb'),stderr=subprocess.STDOUT)
rows=[]
for delay in (3,8,5,5):
    time.sleep(delay)
    state=json.loads((OUT/'viewer/review-session.json').read_text())
    profile=OUT/'viewer/browser-profile';endpoint=profile/'DevToolsActivePort'
    processes=[]
    for proc in psutil.process_iter(['name','cmdline']):
        args=proc.info['cmdline'] or []
        if '-c' in args:continue
        if any('--user-data-dir=' in a and 'truck-weighbridge' in a for a in args):
            processes.append({'pid':proc.pid,'name':proc.info['name'],'created':proc.create_time(),'selected_args':[a for a in args if a.startswith(('--remote-debugging','--user-data-dir','--type='))],'ports':[c.laddr.port for c in proc.net_connections('tcp') if c.status=='LISTEN']})
    rows.append({'state':state,'endpoint':endpoint.read_text() if endpoint.exists() else None,'processes':processes})
    if p.poll() is not None:break
code=p.wait(timeout=110)
(OUT/'browser-diagnosed-processes.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf8')
print('ACCEPTANCE EXIT',code)
print(json.dumps(rows,indent=2))
