"""Reject inconclusive presentation studies; preserve real images and unchanged model."""
from pathlib import Path
import hashlib,json,importlib.util,shutil
from PIL import Image
import psutil
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent;BASE=ROOT/'output/soviet-grocery-store/v19-glass-presentation';MODEL=ROOT/'output/soviet-grocery-store/v18-corner/candidate-e/soviet_grocery_store_v18.glb'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.relative_to(ROOT).as_posix()
def main():
 dest=BASE/'study-verification.json';boards=BASE/'boards';recipe=BASE/'recipe'
 if dest.exists() or boards.exists() or recipe.exists():raise FileExistsError('Fresh study receipt/board/recipe required')
 digest=sha(MODEL);assert digest=='68ebea527d32bc638ddf3f2544adc4f7d82d8dbbc9f6b0b51e654e362d3fcd43'
 assert not list(BASE.rglob('*.glb')) and not list(BASE.rglob('*.blend'))
 decoded=[];manifests=[]
 for label in ('study-b','study-c'):
  manifest=json.loads((BASE/label/'render-manifest.json').read_text());assert manifest['sha256']==digest
  adapter=HERE/('study_b.py' if label=='study-b' else 'study_c.py');assert manifest['renderer_sha256']==sha(adapter)
  for x in manifest['images']:
   p=BASE/label/x['image'];assert sha(p)==x['image_sha256']
   with Image.open(p) as im:im.load();assert im.size==(650,470);decoded.append({'path':rel(p),'sha256':sha(p),'dimensions':list(im.size)})
  manifests.append({'path':rel(BASE/label/'render-manifest.json'),'sha256':sha(BASE/label/'render-manifest.json')})
 for name in ('original-128.png','shadow-caustics-128.png'):
  p=BASE/'study-a'/name
  with Image.open(p) as im:im.load();assert im.size==(900,650);decoded.append({'path':rel(p),'sha256':sha(p),'dimensions':list(im.size),'historical_limit':'Partial A timeout preserved images/log/source; no original complete render manifest. Not reconstructed as a successful A run.'})
 assert not (BASE/'study-a/render-manifest.json').exists()
 before=json.loads((BASE/'study-c/render-manifest.json').read_text())['images'];assert len(before)==3
 for key in ('camera','target','lens','shift'):assert all(x[key]==before[0][key] for x in before)
 owned=[p.pid for p in psutil.process_iter(['name','cmdline']) if (p.info['name'] or '').lower() in ('mixar.exe','blender.exe') and any('soviet_grocery_store/v19/' in str(x).replace('\\','/') for x in p.info['cmdline'] or [])];assert not owned
 spec=importlib.util.spec_from_file_location('unchanged_board_layout',ROOT/'ferramentas/soviet_grocery_store/v15/make_board.py');layout=importlib.util.module_from_spec(spec);spec.loader.exec_module(layout);boards.mkdir();layout.OUT=boards
 records=[]
 records.append(layout.board('sombras-vidro-estudo-nao-adotado.jpg','Vidros — teste de apresentação sem resultado suficiente',[(BASE/'study-c/original-64.png','Original — modelo v18',None),(BASE/'study-c/thin-pane-no-shadow-approximation.png','Sem sombra do vidro — teste',None),(BASE/'study-c/thin-pane-no-shadow-world035.png','Teste + ambiente mais forte',None)],'Mesma câmera/modelo. Desligar sombras é aproximação de render, não correção do vidro. Fundo ainda pouco legível; estudo NÃO adotado.',(570,413)))
 records.append(layout.board('luz-exterior-controle.jpg','Luz exterior adicional — teste não adotado',[(BASE/'study-b/caustics-plus-exterior-fill.png','Vidro presente + luz exterior',None),(BASE/'study-b/same-fill-glass-hidden-control.png','Controle — vidro oculto',None)],'Mesmas luzes/câmera neste par. Reflexos ficaram desiguais e fachada clara demais; controle não é um modelo sem vidro entregue.',(650,470)))
 (boards/'board-manifest.json').write_text(json.dumps({'model_sha256':digest,'boards':records,'adopted':False},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 sources=[p for p in HERE.iterdir() if p.is_file() and p.suffix=='.py'];recipe.mkdir();snapshots=[]
 for p in sources:
  q=recipe/p.name;shutil.copy2(p,q);assert sha(p)==sha(q);snapshots.append({'path':rel(p),'snapshot':rel(q),'sha256':sha(p)})
 out={'model':rel(MODEL),'model_sha256':digest,'model_unchanged':True,'new_model_created':False,'presentation_only':True,'checks_passed':True,'adopted':False,'result':'No sufficient perceptual improvement. Shadow-caustic flags alone retained dark backdrop. Strong exterior light created uneven bright reflections and washed the facade. Disabling glass shadow visibility at original and stronger world intensity still left backdrop poorly readable; no approximation adopted.','limits':['A stopped on outer timeout after two saved images; partial run has no final manifest and is not reported completed. Owned process absent afterward. B/C completed with independent manifests.','A uses 900x650 128 samples; B/C use 650x470 64 samples; only within-pair comparisons have identical sampling/resolution.','C study-settings caustics_casters key is a mislabeled list of glass object identities inherited from A, not evidence caustics flags were enabled. C code did not enable those flags; it only disabled shadow visibility, then changed world strength.','Material pointer identity/mesh counts are study checks, not standalone proof of all scene fields; unchanged GLB hash is authoritative for delivered asset preservation.','Finite tests and previews do not establish general renderer correctness, native Godot integration or human appearance approval.'],'decoded_images':decoded,'manifests':manifests,'boards':records,'recipe':snapshots,'human_visual_acceptance':'pending','source_glb_retained':True,'owned_renderers_remaining':owned}
 dest.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps({'receipt':rel(dest),'model_sha256':digest,'model_unchanged':True,'adopted':False,'decoded_images':len(decoded),'boards':len(records)},ensure_ascii=False))
if __name__=='__main__':main()
