"""127 isolated sample board; do not label as an updated building."""
from pathlib import Path
import hashlib,json,runpy
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment127';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    c=json.loads((OUT/'claim.json').read_text());rows=[]
    for case in ('control125','candidate127'):
        p=OUT/('capture-'+case)/'manifest.json';m=json.loads(p.read_text());assert sha(m['model'])==m['model_sha256'];assert sha(m['render'])==m['render_sha256'];rows.append(m)
    assert rows[0]['scene']==rows[1]['scene'];helper=runpy.run_path(str(Path(__file__).with_name('boards_polarity122.py')));make=helper['make'];make.__globals__['OUT']=OUT
    board=make('amostra-multiescala127.jpg',(1200,700),[('Referência — outra luz/perspectiva',Path(c['reference']),(70,100,650,700)),('125 — recorte real isolado',Path(rows[0]['render']),(110,110,875,880)),('127 — nova amostra de formas',Path(rows[1]['render']),(110,110,875,880))],['Amostras isoladas com o mesmo material, câmera e luz. O prédio não foi modificado.','Lascas de vários tamanhos; ainda faltam a irregularidade e o contraste mineral da referência.'],560)
    q=OUT/'board127.json';assert not q.exists();q.write_text(json.dumps({'board':board,'actual_control_and_candidate_imported':True,'same_sample_presentation':True,'comparison_is_not_photo_calibration':True,'building_changed':False,'generator_sha256':sha(__file__),'helper_sha256':sha(Path(__file__).with_name('boards_polarity122.py'))},indent=2,ensure_ascii=False),encoding='utf-8');print('PATCH127_BOARD_OK',q)


if __name__=='__main__':main()
