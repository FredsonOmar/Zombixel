"""131 matched close comparisons, separate from old whole-patch cameras."""
from pathlib import Path
import hashlib,json,runpy
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment131'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    c=json.loads((OUT/'claim.json').read_text());rows=[json.loads((OUT/('capture-'+case)/'manifest.json').read_text()) for case in ('before','after')]
    assert rows[0]['scene']==rows[1]['scene']
    for row in rows:assert sha(row['model'])==row['model_sha256'] and sha(row['render'])==row['render_sha256']
    helper=runpy.run_path(str(Path(__file__).with_name('boards_polarity122.py')));make=helper['make'];make.__globals__['OUT']=OUT
    boards=[]
    for name,crop,reference in [('comparacao-contorno131.jpg',(180,180,630,630),(400,470,650,730)),('borda-detalhe131.jpg',(290,280,530,510),(500,540,580,620))]:
        boards.append(make(name,(1200,700),[('Referência: outra luz e escala',Path(c['reference']),reference),('129: antes, câmera local',Path(rows[0]['render']),crop),('131: cortes locais, mesma câmera',Path(rows[1]['render']),crop)],['Mudou só o recorte de algumas faces. Altura máxima, material e luz preservados.','Os degraus nas bordas já existiam no controle; o ensaio não resolveu esse limite da malha.'],560))
    with (OUT/'boards131.json').open('x',encoding='utf-8') as f:json.dump({'boards':boards,'generator_sha256':sha(__file__),'helper_sha256':sha(Path(__file__).with_name('boards_polarity122.py')),'new_matched_local_camera_not_photo_calibration':True,'lighting_same':True,'reference_crop_native_sizes':[[250,260],[80,80]],'no_new_information_from_upscaling':True,'building_changed':False},f,indent=2,ensure_ascii=False)
    print('LOCAL131_BOARDS_OK')


if __name__=='__main__':main()
