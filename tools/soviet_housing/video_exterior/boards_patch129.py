"""129 actual compound-profile sample comparison; not a building update."""
from pathlib import Path
import hashlib,json,runpy
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment129'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    c=json.loads((OUT/'claim.json').read_text());d=json.loads(Path(c['source_delivery']).read_text())
    before=next(x['record'] for x in d['captures'] if x['record']['case']=='candidate127')
    after=json.loads((OUT/'capture-candidate129/manifest.json').read_text())
    assert before['scene']==after['scene']
    for row in (before,after):
        assert sha(row['model'])==row['model_sha256'];assert sha(row['render'])==row['render_sha256']
    helper=runpy.run_path(str(Path(__file__).with_name('boards_polarity122.py')));make=helper['make'];make.__globals__['OUT']=OUT
    boards=[]
    for name,crop,reference in [('comparacao-agregado129.jpg',(110,110,875,880),(70,100,650,700)),('grupos-detalhe129.jpg',(300,250,740,690),(100,250,540,690))]:
        boards.append(make(name,(1200,700),[('Referência: outra luz/perspectiva',Path(c['reference']),reference),('127: amostra anterior',Path(before['render']),crop),('129: grupos com cristas truncadas',Path(after['render']),crop)],['Mudou o perfil de grupos de agregados. Mesmos mapas, câmera e luz; prédio intacto.','Ainda há formas geométricas demais; estudo não adotado como acabamento final.'],560))
    report={'boards':boards,'same_camera_light':True,'generator_sha256':sha(__file__),
            'helper_sha256':sha(Path(__file__).with_name('boards_polarity122.py')),'building_changed':False}
    with (OUT/'boards129.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2,ensure_ascii=False)
    print('PATCH129_BOARDS_OK')


if __name__=='__main__':main()
