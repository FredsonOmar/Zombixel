"""Patient-room-only adapter of the existing isolated window review lifecycle."""
from pathlib import Path
import hashlib
import json
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'ferramentas'),str(Path(__file__).resolve().parent)]
import review_glock19 as lifecycle
from test_assets import load
OUT=ROOT/'output/hospital-patient-room'
MODEL=ROOT/'assets/environment_3d/hospital_patient_room/hospital_patient_room.glb'
UI=ROOT/'ferramentas/catalog_ui'

def prepare():
    audit,report,meta,bounds,images=load()
    assert not report['errors'] and len(images)==6
    assert hashlib.sha256(MODEL.read_bytes()).hexdigest()==meta['sha256']
    assert report['statistics']['meshes']==meta['meshes'] and report['statistics']['triangles']==meta['triangles']
    data={'hospital-patient-room':{'label':meta['label'],'url':'/asset.glb','description':'Quarto de paciente autoral; avaliação estética pendente'}}
    page=(UI/'viewer.html').read_text(encoding='utf-8').replace('__MODEL_JSON__',json.dumps(data,ensure_ascii=False))
    page=page.replace('<title>Modelo 3D</title>','<title>Quarto hospitalar — avaliação</title>')
    page=page.replace('</style>','.views{display:flex!important;position:absolute;bottom:12px;left:12px;gap:6px;z-index:2}.views button{padding:7px 12px;background:#fff;border:1px solid #bbb;border-radius:6px;cursor:pointer}</style>')
    page=page.replace('<button data-view="reset">Reiniciar</button>','<button data-view="reset">3/4</button><button data-view="front">Frente</button><button data-view="reverse">Outro ângulo</button><button data-view="top">Planta</button>')
    runtime=(UI/'viewer.js').read_text(encoding='utf-8')
    anchor="if(view==='front')"
    assert runtime.count(anchor)==1
    runtime=runtime.replace(anchor,"if(view==='reverse'){camera.up.set(0,1,0);camera.position.set(fitDistance*.25,targetY+fitDistance*.8,fitDistance)}\n     else if(view==='front')")
    runtime=runtime.replace('targetY+fitDistance*.39','targetY+fitDistance*.65')
    fit='fitDistance=Math.max(size.y/(2*Math.tan(vfov/2)),size.x/(2*Math.tan(hfov/2)),size.z/(2*Math.tan(hfov/2)))*1.48;'
    assert runtime.count(fit)==1
    runtime=runtime.replace(fit,'fitDistance=radius/Math.sin(Math.min(vfov,hfov)/2)*1.10;')
    OUT.mkdir(parents=True,exist_ok=True);path=OUT/'review.html'
    if not path.exists() or path.read_text(encoding='utf-8')!=page:lifecycle.atomic_write(path,page.encode('utf-8'))
    return page.encode('utf-8'),runtime.encode('utf-8'),MODEL,meta

if __name__=='__main__':
    lifecycle.OUT=OUT;lifecycle.prepare=prepare
    try:lifecycle.main()
    except Exception:
        import traceback
        OUT.mkdir(parents=True,exist_ok=True);(OUT/'review-error.txt').write_text(traceback.format_exc(),encoding='utf-8')
        raise
