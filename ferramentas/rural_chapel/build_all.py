"""Complete reproducible entry: raw export, guarded correction, audit, publish.
Never deliver build.py's uncorrected output alone.
"""
from pathlib import Path
import hashlib,json,os,subprocess,sys
from audit_glb import Audit, ROOT
from verify_geometry import inspect
OUT=ROOT/'output/rural-chapel'
MODEL=ROOT/'assets/environment_3d/rural_chapel/capela_rural.glb'
TOKEN='8728bdd3a1d241a79b5be78ffe9a6c00'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def owner():
    c=json.loads((ROOT/'ferramentas/rural_chapel/ownership.json').read_text())
    assert c['owner']=='modular-staircase-waiting-restroom-sequence' and c['token']==TOKEN

def main():
    owner();OUT.mkdir(parents=True,exist_ok=True);rounds=[]
    for i in range(2):
        log=OUT/f'build-round-{i+1}.log'
        with log.open('w',encoding='utf-8') as f:
            subprocess.run(['C:/Program Files/Mixar/mixar.exe','-b','--factory-startup','--threads','4','--python-exit-code','5','--python',str(ROOT/'ferramentas/rural_chapel/build.py')],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,check=True,timeout=150)
        result=subprocess.run([sys.executable,str(ROOT/'ferramentas/rural_chapel/guarded_fix.py')],cwd=ROOT,capture_output=True,text=True,check=True,timeout=60)
        correction=json.loads(result.stdout);(OUT/f'tangent-round-{i+1}.json').write_text(json.dumps(correction,indent=2),encoding='utf-8')
        p=OUT/'chapel_candidate.glb'; audit=Audit(p).run();geometry=inspect(p)
        assert not audit['errors'],audit['errors'];assert geometry['status']=='PASS',[c for c in geometry['checks'] if not c['passed']]
        rounds.append({'round':i+1,'sha256':digest(p),'raw_sha256':correction['raw_sha256'],'correction':correction,'resource_totals':audit['stats']['totals']})
    assert rounds[0]['sha256']==rounds[1]['sha256'],'Nondeterministic export'
    owner();payload=p.read_bytes();MODEL.parent.mkdir(parents=True,exist_ok=True)
    temp=MODEL.with_suffix('.candidate');temp.write_bytes(payload);os.replace(temp,MODEL)
    audit=Audit(MODEL).run();geometry=inspect(MODEL);assert not audit['errors'] and geometry['status']=='PASS'
    from audit_geometry import triangles
    a=Audit(MODEL);a.parse();parts=triangles(a)
    import numpy as np
    points=np.concatenate([t.reshape(-1,3) for _,t in parts]);lo=points.min(axis=0);hi=points.max(axis=0)
    sources=json.loads((OUT/'source-records.json').read_text(encoding='utf-8'))
    for s in sources:assert digest(ROOT/s['path'])==s['sha256']
    meta={'id':'rural_chapel','label':'Capela rural','sha256':digest(MODEL),'meshes':len(a.doc['meshes']),'triangles':audit['stats']['totals']['triangles'],'images':len(audit['stats']['images']),'dimensions_m_gltf_xyz':(hi-lo).tolist(),'bounds_gltf_xyz':[lo.tolist(),hi.tolist()],'method':'geometria original por script local Mixar/bpy, sem gerador externo','recipe':'ferramentas/rural_chapel/build_all.py','sources':sources,'scope':'um exterior estático, medidas artísticas; sem interiores/colisões/gameplay','aesthetic_approval':'pending','glass_limitation':'painéis opacos azul-escuros de acabamento simplificado; sem transparência certificada'}
    MODEL.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8')
    (OUT/'final-audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf-8')
    (OUT/'geometry.json').write_text(json.dumps(geometry,ensure_ascii=False,indent=2),encoding='utf-8')
    (OUT/'determinism.json').write_text(json.dumps({'recipe':'ferramentas/rural_chapel/build_all.py','rounds':rounds,'byte_identical':True,'final_sha256':meta['sha256']},indent=2),encoding='utf-8')
    print(json.dumps({'model':str(MODEL),'sha256':meta['sha256'],'meshes':meta['meshes'],'triangles':meta['triangles'],'images':meta['images'],'geometry_checks':len(geometry['checks']),'deterministic':True},indent=2))
if __name__=='__main__':main()
