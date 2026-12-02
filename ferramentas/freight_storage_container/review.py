"""Container-only adapter for the existing read-only window-scoped viewer."""
from pathlib import Path
import hashlib
import json
import sys
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'ferramentas'))
import review_glock19 as lifecycle
OUT = ROOT / 'output/freight-storage-container'
MODEL = ROOT / 'assets/environment_3d/freight_storage_container/conteiner_carga.glb'
UI = ROOT / 'ferramentas/catalog_ui'

def prepare():
    claim = json.loads((ROOT / 'ferramentas/freight_storage_container/ownership.json').read_text(encoding='utf8'))
    if claim['owner'] != 'fountain-follow-on-freight-container':
        raise ValueError('Namespace pertence a outro produtor')
    metadata = json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf8'))
    raw = MODEL.read_bytes()
    if hashlib.sha256(raw).hexdigest() != metadata['sha256']:
        raise ValueError('Modelo difere do hash publicado')
    if lifecycle.validate_glb(raw) != metadata['meshes']:
        raise ValueError('Inventário de malhas divergente')
    models = {'freight-storage-container': {'label': metadata['label'], 'url': '/asset.glb',
              'description': 'Contêiner fechado autoral; avaliação visual pendente'}}
    page = (UI / 'viewer.html').read_text(encoding='utf8')
    if page.count('__MODEL_JSON__') != 1:
        raise ValueError('Template de visualização mudou')
    page = page.replace('__MODEL_JSON__', json.dumps(models, ensure_ascii=False).replace('<', '\\u003c'))
    page = page.replace('<title>Modelo 3D</title>', '<title>Contêiner de carga — avaliação</title>')
    page = page.replace('</style>', '.views{display:flex!important;position:absolute;bottom:12px;left:12px;gap:6px;z-index:2}.views button{padding:7px 12px;background:#fff;border:1px solid #bbb;border-radius:6px;cursor:pointer}</style>')
    page = page.replace('<button data-view="reset">Reiniciar</button>', '<button data-view="reset">3/4</button><button data-view="front">Frente</button><button data-view="reverse">Verso</button><button data-view="top">Topo</button>')
    runtime = (UI / 'viewer.js').read_text(encoding='utf8')
    replacements = [
        ("if(view==='front')", "if(view==='reverse'){camera.up.set(0,1,0);camera.position.set(fitDistance*.65,targetY+fitDistance*.45,-fitDistance*.7)}\n     else if(view==='front')"),
        ('camera.position.set(0,targetY+fitDistance*.18,fitDistance)', 'camera.position.set(-fitDistance,targetY+fitDistance*.18,0)'),
        ('camera.position.set(fitDistance*.60,targetY+fitDistance*.39,fitDistance*.69)', 'camera.position.set(-fitDistance*.60,targetY+fitDistance*.39,fitDistance*.69)'),
        ('fitDistance=Math.max(size.y/(2*Math.tan(vfov/2)),size.x/(2*Math.tan(hfov/2)),size.z/(2*Math.tan(hfov/2)))*1.48;', 'fitDistance=radius/Math.sin(Math.min(vfov,hfov)/2)*1.10;'),
        ('     controls.target.set(0,targetY,0);', '     const damping=controls.enableDamping;controls.enableDamping=false;controls.update();controls.enableDamping=damping;\n     controls.target.set(0,targetY,0);')]
    for old, new in replacements:
        if runtime.count(old) != 1:
            raise ValueError('Contrato de câmera mudou: ' + old)
        runtime = runtime.replace(old, new)
    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / 'review.html'
    if not target.exists() or target.read_text(encoding='utf8') != page:
        lifecycle.atomic_write(target, page.encode('utf8'))
    return page.encode('utf8'), runtime.encode('utf8'), MODEL, metadata

if __name__ == '__main__':
    lifecycle.OUT = OUT
    lifecycle.prepare = prepare
    try:
        lifecycle.main()
    except Exception:
        import traceback
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / 'review-error.txt').write_text(traceback.format_exc(), encoding='utf8')
        raise
