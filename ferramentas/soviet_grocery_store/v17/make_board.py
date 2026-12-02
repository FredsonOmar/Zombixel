"""Reference and exact same-camera concrete finish comparison boards."""
from pathlib import Path
import importlib.util,json,hashlib
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'output/soviet-grocery-store/v17-concrete';OUT=BASE/'boards'
s=importlib.util.spec_from_file_location('existing_board_layout',ROOT/'ferramentas/soviet_grocery_store/v15/make_board.py');layout=importlib.util.module_from_spec(s);s.loader.exec_module(layout);layout.OUT=OUT
if __name__=='__main__':
 if OUT.exists():raise FileExistsError(OUT)
 OUT.mkdir();ref=ROOT/'references/soviet-grocery-store/user-reference.png';before=BASE/'renders-before-a';after=BASE/'renders-after-c';records=[]
 records.append(layout.board('concreto-referencia-antes-depois.jpg','Concreto — primeiro refinamento do acabamento visível',[(ref,'Referência',None),(before/'exterior-context.png','Antes — v16',None),(after/'exterior-context.png','Depois — v17',None)],'A/B na mesma câmera e luz. Somente cor do concreto selecionado; geometria, pintura, vidro e grades preservados. Não é reconstrução medida.',(610,400)))
 records.append(layout.board('marquise-referencia-antes-depois.jpg','Marquise — manchas minerais e escorridos localizados',[(ref,'Referência — detalhe',(585,175,1095,300)),(before/'canopy-close.png','Antes — v16',None),(after/'canopy-close.png','Depois — v17',None)],'Forma, normal e rugosidade originais mantidos. Alteração de cor não cria descascado em relevo nem confirma a condição física da peça.',(610,400)))
 records.append(layout.board('escada-antes-depois.jpg','Escada — acabamento antes e depois',[(before/'steps-close.png','Antes — v16',None),(after/'steps-close.png','Depois — v17',None)],'Mesmos degraus, patamar e corrimãos. Sujeira/variação de cor autorais concentradas nas superfícies e contatos existentes.',(780,539)))
 manifest={'model_sha256':hashlib.sha256((BASE/'candidate-c/soviet_grocery_store_v17.glb').read_bytes()).hexdigest(),'baseline_sha256':hashlib.sha256((ROOT/'output/soviet-grocery-store/v16-grilles/candidate-c/soviet_grocery_store_v16.glb').read_bytes()).hexdigest(),'boards':records,'human_visual_acceptance':'pending'};(OUT/'board-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(manifest,ensure_ascii=False))
