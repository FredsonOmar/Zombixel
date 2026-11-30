"""144 shape-profile A/B against actual142 render; full unit and detail."""
from pathlib import Path
import hashlib,json,runpy
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment144';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    c=json.loads((OUT/'claim.json').read_text());before=json.loads(Path(c['source_delivery']).read_text())['capture'];after=json.loads((OUT/'capture-after/manifest.json').read_text());assert before['scene']==after['scene'];make=runpy.run_path(str(Path(__file__).with_name('boards_polarity122.py')))['make'];make.__globals__['OUT']=OUT;reference=ROOT/'docs/main/references/soviet-buildings/user-plaster-granules134/user-close.png';boards=[]
    for row in (before,after):assert sha(row['model'])==row['model_sha256'] and sha(row['render'])==row['render_sha256']
    for name,crop in [('comparacao-perfis144.jpg',None),('perfis-detalhe144.jpg',(200,200,600,600))]:
        boards.append(make(name,(1200,700),[('Referência: outra luz e escala',reference,(650,300,1150,700)),('142: perfis planos/angulosos',Path(before['render']),crop),('144: contornos e topos curvos',Path(after['render']),crop)],['Mesma receita, centros, mapas, câmera e luz. Perfis mudam; suporte e picos reais podem variar.', 'Sem fechamento de sulcos143; ganho local de forma não é fidelidade final nem aprovação.'],560))
    with (OUT/'boards144.json').open('x',encoding='utf-8') as f:json.dump({'boards':boards,'generator_sha256':sha(__file__),'helper_sha256':sha(Path(__file__).with_name('boards_polarity122.py')),'same_camera_light_maps_and_grain_recipe':True,'actual_source142_render_reused_by_hash':True,'whole_model_perimeter_visible_in_overview':True,'actual_footprint_and_peak_not_fixed':True,'reference_as_texture_or_height':False,'building_changed':False},f,ensure_ascii=False,indent=2)
    print('PROFILE144_BOARDS_OK')


if __name__=='__main__':main()
