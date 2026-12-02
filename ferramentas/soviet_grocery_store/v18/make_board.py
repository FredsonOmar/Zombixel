"""Visible fixed-camera comparison, no invented material replacement."""
from pathlib import Path
import importlib.util,json,hashlib
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'output/soviet-grocery-store/v18-corner';OUT=BASE/'boards'
s=importlib.util.spec_from_file_location('existing_board_layout',ROOT/'ferramentas/soviet_grocery_store/v15/make_board.py');layout=importlib.util.module_from_spec(s);s.loader.exec_module(layout);layout.OUT=OUT
if __name__=='__main__':
 if OUT.exists():raise FileExistsError(OUT)
 OUT.mkdir();ref=ROOT/'references/soviet-grocery-store/user-reference.png';before=BASE/'renders-before-a';after=BASE/'renders-after-e';records=[]
 records.append(layout.board('quina-antes-depois.jpg','Quina esquerda — removida a faixa preta da junção',[(before/'corner-close.png','Antes — v17',None),(after/'corner-close.png','Depois — v18',None)],'Mesma câmera e luz, mesmos materiais/mapas. Retornos sobrepostos recortados e revestimento vermelho unido à face lateral existente.',(620,690)))
 records.append(layout.board('coroamento-antes-depois.jpg','Mesmo encontro — correção local na borda superior',[(before/'corner-upper.png','Antes — v17',None),(after/'corner-upper.png','Depois — v18',None)],'Reparo do retorno coincidente apenas nesta quina. Não é reformulação do telhado ou novo acabamento de concreto.',(780,539)))
 records.append(layout.board('conjunto-referencia-antes-depois.jpg','Mercearia — junção corrigida, restante preservado',[(ref,'Referência',None),(before/'exterior-context.png','Antes — v17',None),(after/'exterior-context.png','Depois — v18',None)],'A/B fixo; foto com perspectiva própria. Vidro escuro e diferenças de desgaste/semelhança global não encerrados nesta rodada.',(610,400)))
 manifest={'model_sha256':hashlib.sha256((BASE/'candidate-e/soviet_grocery_store_v18.glb').read_bytes()).hexdigest(),'baseline_sha256':hashlib.sha256((ROOT/'output/soviet-grocery-store/v17-concrete/candidate-c/soviet_grocery_store_v17.glb').read_bytes()).hexdigest(),'boards':records,'human_visual_acceptance':'pending'};(OUT/'board-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(manifest,ensure_ascii=False))
