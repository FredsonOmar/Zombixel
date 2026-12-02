"""143 paired actual142/143 geometry-only cohesion trial; keep full sample visible."""
from pathlib import Path
import hashlib,json,runpy
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment143';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    c=json.loads((OUT/'claim.json').read_text());before=json.loads(Path(c['source_delivery']).read_text())['capture'];after=json.loads((OUT/'capture-after/manifest.json').read_text());assert before['scene']==after['scene'];make=runpy.run_path(str(Path(__file__).with_name('boards_polarity122.py')))['make'];make.__globals__['OUT']=OUT;reference=ROOT/'docs/main/references/soviet-buildings/user-plaster-granules134/user-close.png'
    for row in (before,after):assert sha(row['model'])==row['model_sha256'] and sha(row['render'])==row['render_sha256']
    boards=[]
    for name,crop in [('comparacao-coesao143.jpg',None),('coesao-detalhe143.jpg',(200,200,600,600))]:
        boards.append(make(name,(1200,700),[('Referência: outra luz e escala',reference,(650,300,1150,700)),('142: sulcos anteriores',Path(before['render']),crop),('143: preenchimento de sulcos',Path(after['render']),crop)],['Topos protegidos mantidos em posição; mesma receita de grãos, mapas, câmera e luz.', 'Teste geométrico de união de sulcos; não é o prédio final nem aprovação estética.'],560))
    with (OUT/'boards143.json').open('x',encoding='utf-8') as f:json.dump({'boards':boards,'generator_sha256':sha(__file__),'helper_sha256':sha(Path(__file__).with_name('boards_polarity122.py')),'same_camera_light_maps_and_grain_recipe':True,'actual_source142_render_reused_by_hash':True,'whole_model_perimeter_visible_in_overview':True,'reference_as_texture_or_height':False,'building_changed':False},f,ensure_ascii=False,indent=2)
    print('COHESION143_BOARDS_OK')


if __name__=='__main__':main()
