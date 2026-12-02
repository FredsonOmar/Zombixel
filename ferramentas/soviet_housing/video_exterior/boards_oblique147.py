"""147 supplemental oblique A/B, changes in camera kept separate from geometry."""
from pathlib import Path
import hashlib,json,runpy
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment147';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    c=json.loads((OUT/'claim.json').read_text());pair=json.loads((OUT/'oblique-pair147.json').read_text());rows=pair['rows'];assert len(rows)==2;assert sha(pair['adapter'])==pair['adapter_sha256'];assert sha(c['reference'])==c['reference_sha256']
    scenes=[]
    for row in rows:
        assert sha(row['model'])==row['model_sha256'] and sha(row['render'])==row['render_sha256'];assert sha(row['manifest'])==row['manifest_sha256'];scenes.append(json.loads(Path(row['manifest']).read_text())['scene'])
    assert scenes[0]==scenes[1];make=runpy.run_path(str(Path(__file__).with_name('boards_polarity122.py')))['make'];make.__globals__['OUT']=OUT;boards=[]
    for name,crop in [('comparacao-obliqua147.jpg',None),('obliqua-detalhe147.jpg',(200,300,510,600))]:
        boards.append(make(name,(1200,700),[('Referência: perfil em foco',Path(c['reference']),(100,130,900,500)),('146: câmera oblíqua',Path(rows[0]['render']),crop),('147: mesma câmera oblíqua',Path(rows[1]['render']),crop)],['A/B: mesmos arquivos e luz do frontal; apenas a câmera foi mudada nos dois.','147 marca mais a borda, mas ainda não recupera a crosta rugosa. Foto: outra luz/escala.'],560))
    with (OUT/'boards-oblique147.json').open('x',encoding='utf-8') as f:json.dump({'boards':boards,'generator_sha256':sha(__file__),'oblique_pair_sha256':sha(OUT/'oblique-pair147.json'),'only_camera_change_from_frontal':True,'hypothesis_visual_outcome':'Transition read improves locally but remains line-like, insufficient connected mineral crust; not adopted.'},f,ensure_ascii=False,indent=2)
    print('OBLIQUE147_BOARDS_OK')


if __name__=='__main__':main()
