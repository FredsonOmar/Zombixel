"""Inspected original reference and identical-camera grille comparisons."""
from pathlib import Path
import importlib.util,json,hashlib
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'output/soviet-grocery-store/v16-grilles';OUT=BASE/'boards'
s=importlib.util.spec_from_file_location('board_layout',ROOT/'ferramentas/soviet_grocery_store/v15/make_board.py');layout=importlib.util.module_from_spec(s);s.loader.exec_module(layout);layout.OUT=OUT
if __name__=='__main__':
 if OUT.exists():raise FileExistsError(OUT)
 OUT.mkdir();ref=ROOT/'references/soviet-grocery-store/user-reference.png';before=BASE/'renders-before-b';after=BASE/'renders-after-c';records=[]
 records.append(layout.board('grades-referencia-antes-depois.jpg','Grades — curvas menos repetitivas nas três vitrines',[(ref,'Referência',(970,270,1690,665)),(before/'storefront-front.png','Antes — v15',(72,195,1028,549)),(after/'storefront-front.png','Depois — v16',(72,195,1028,549))],'Mesmos perfis, vidro, câmera e luz no A/B. Fios refeitos com curvas individuais e espessura um pouco menor; formas autorais, não dobras medidas.',(610,400)))
 records.append(layout.board('grades-close-antes-depois.jpg','Grade — detalhe na mesma câmera e iluminação',[(before/'grille-close.png','Antes — v15',None),(after/'grille-close.png','Depois — v16',None)],'Mesmos pontos nominais de fixação e quantidade de segmentos. A irregularidade mudou sem repintar a fachada nem alterar o material do vidro.',(780,539)))
 manifest={'model_sha256':hashlib.sha256((BASE/'candidate-c/soviet_grocery_store_v16.glb').read_bytes()).hexdigest(),'baseline_sha256':hashlib.sha256((ROOT/'output/soviet-grocery-store/v15-storefront/candidate-a/soviet_grocery_store_v15.glb').read_bytes()).hexdigest(),'boards':records,'baseline_capture':'Existing renders-before-b checked against frozen adapter; current adapter differs only in default candidate/output paths. Camera/light recipe identical.','human_visual_acceptance':'pending'};(OUT/'board-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(manifest,ensure_ascii=False))
