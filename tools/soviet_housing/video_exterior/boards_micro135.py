"""135 method comparison: normal-only134 vs actual microgeometry135, sameheight source.
New reference is not matched camera/scale. Do not claim triangle count as realism.
"""
from pathlib import Path
import hashlib,json,runpy
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment135'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    c=json.loads((OUT/'claim.json').read_text());previous=json.loads(Path(c['source134_delivery']).read_text())['capture'];new=json.loads((OUT/'capture-after/manifest.json').read_text());assert previous['scene']==new['scene']
    for row in (previous,new):assert sha(row['model'])==row['model_sha256'] and sha(row['render'])==row['render_sha256']
    helper=runpy.run_path(str(Path(__file__).with_name('boards_polarity122.py')));make=helper['make'];make.__globals__['OUT']=OUT;boards=[]
    for name,crop,ref in [('comparacao-microgeometria135.jpg',(180,180,630,630),(650,300,1150,700)),('micrograo-detalhe135.jpg',(290,280,530,510),(780,390,1040,640))]:
        boards.append(make(name,(1200,700),[('Referência: outra luz e escala',Path(c['reference']),ref),('134: grão no mapa de normais',Path(previous['render']),crop),('135: mesmo campo em geometria',Path(new['render']),crop)],['Mesmo campo de alturas, câmera, luz, cor e rugosidade. O grão fino não foi duplicado.',
            'A malha ficou mais pesada; a forma das lascas maiores continua diferente da referência.'],560))
    with (OUT/'boards135.json').open('x',encoding='utf-8') as f:json.dump({'boards':boards,'generator_sha256':sha(__file__),'helper_sha256':sha(Path(__file__).with_name('boards_polarity122.py')),'same_camera_light_raw128samples':True,'comparison_changes_finegrain_representation':'134normalcomposition vs135actualheightand132basenormal,notbothsimultaneously','reference_not_physical_scale_calibration':True,'building_changed':False},f,indent=2,ensure_ascii=False)
    print('MICRO135_BOARDS_OK')


if __name__=='__main__':main()
