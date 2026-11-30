"""152 primary134 and matched subdivided/reevaluated pair, presentation only."""
from pathlib import Path
import hashlib,json,runpy
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment152';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    c=json.loads((OUT/'claim.json').read_text());pair=[json.loads((OUT/('capture-'+case)/'manifest.json').read_text()) for case in ('control_subdiv151','candidate152')];assert pair[0]['scene']==pair[1]['scene'];assert sha(c['primary_reference'])==c['primary_reference_sha256']
    for row in pair:assert sha(row['model'])==row['model_sha256'] and sha(row['render'])==row['render_sha256']
    make=runpy.run_path(str(Path(__file__).with_name('boards_polarity122.py')))['make'];make.__globals__['OUT']=OUT;boards=[]
    for name,crop,refcrop in [('comparacao-amostragem152.jpg',None,None),('amostragem-detalhe152.jpg',(200,200,600,600),(650,300,1150,700))]:
        boards.append(make(name,(1200,700),[('134: alvo principal',Path(c['primary_reference']),refcrop),('151 subdividido: controle',Path(pair[0]['render']),crop),('152: mesma receita recalculada',Path(pair[1]['render']),crop)],['Ambos com819200triângulos; receitas/material/câmera/luz iguais. Macro149interpolado igual.','Reavaliação também inclui substrato132. Foto: outra luz/escala; não aprovação.'],560))
    with (OUT/'boards152.json').open('x',encoding='utf-8') as f:json.dump({'boards':boards,'generator_sha256':sha(__file__),'helper_sha256':sha(Path(__file__).with_name('boards_polarity122.py')),'same_scene':True,'same641grid':True,'original_anchors_exact':True,'primary134_only_appearance_reference':True,'appearance_approved':False,'engine_integrated':False},f,ensure_ascii=False,indent=2)
    print('SAMPLING152_BOARDS_OK')


if __name__=='__main__':main()
