"""132 actual analytic local refinement vs frozen129 control, not131 cuts."""
from pathlib import Path
import hashlib,json,runpy
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment132'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    c=json.loads((OUT/'claim.json').read_text());before=json.loads(Path(c['control_capture']).read_text());after=json.loads((OUT/'capture-after/manifest.json').read_text())
    assert before['scene']==after['scene']
    for row in (before,after):assert sha(row['model'])==row['model_sha256'] and sha(row['render'])==row['render_sha256']
    helper=runpy.run_path(str(Path(__file__).with_name('boards_polarity122.py')));make=helper['make'];make.__globals__['OUT']=OUT
    boards=[]
    for name,crop,ref in [('comparacao-contorno132.jpg',(180,180,630,630),(400,470,650,730)),('borda-detalhe132.jpg',(290,280,530,510),(500,540,580,620))]:
        boards.append(make(name,(1200,700),[('Referência: outra luz e escala',Path(c['reference']),ref),('129: grade anterior, sem cortes131',Path(before['render']),crop),('132: reavaliação local mais fina',Path(after['render']),crop)],['Mesmos parâmetros de forma, mapas, câmera e luz. Não são os cortes do ensaio131.','Os degraus diminuíram neste trecho; faces ainda lisas e regulares demais para a referência.'],560))
    with (OUT/'boards132.json').open('x',encoding='utf-8') as f:json.dump({'boards':boards,'generator_sha256':sha(__file__),'helper_sha256':sha(Path(__file__).with_name('boards_polarity122.py')),'same_local_camera_light_raw128samples':True,'reference_crop_native_sizes':[[250,260],[80,80]],'no_detail_recovered_by_upscaling_reference':True,'building_changed':False},f,indent=2,ensure_ascii=False)
    print('LOCAL132_BOARDS_OK')


if __name__=='__main__':main()
