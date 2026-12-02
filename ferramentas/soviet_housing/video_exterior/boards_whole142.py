"""142 whole unit overview and detail; identify changed comparison unit/finish."""
from pathlib import Path
import hashlib,json,runpy
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment142';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    c=json.loads((OUT/'claim.json').read_text());reference=ROOT/'docs/main/references/soviet-buildings/user-plaster-granules134/user-close.png';rows=[json.loads((OUT/('capture-'+case)/'manifest.json').read_text()) for case in ('control140_shape','candidate142')];assert rows[0]['scene']==rows[1]['scene'];make=runpy.run_path(str(Path(__file__).with_name('boards_polarity122.py')))['make'];make.__globals__['OUT']=OUT
    for row in rows:assert sha(row['model'])==row['model_sha256'] and sha(row['render'])==row['render_sha256']
    boards=[]
    for name,crop in [('comparacao-amostra-inteira142.jpg',None),('amostra-inteira-detalhe142.jpg',(200,200,600,600))]:
        boards.append(make(name,(1200,700),[('Referência: outra luz e escala',reference,(650,300,1150,700)),('Forma140 / acabamento comum142',Path(rows[0]['render']),crop),('142: grãos na amostra inteira',Path(rows[1]['render']),crop)],['Ambos: mesma câmera/luz e acabamento142. Controle derivado140, não o render140 original.', 'Nova unidade local e distribuição global, sem máscara interna; não é prédio final nem aceite estético.'],560))
    with (OUT/'boards142.json').open('x',encoding='utf-8') as f:json.dump({'boards':boards,'generator_sha256':sha(__file__),'helper_sha256':sha(Path(__file__).with_name('boards_polarity122.py')),'same_camera_light_raw128samples':True,'both_cases_shared_whole142_finish':True,'control140_geometry_resampled_with_recomputed_normals':True,'not_single_parameter_AB_or_original140_render_pixel_equivalence':True,'overview_shows_entire_model_and_real_perimeter':True,'detail_is_crop_only_overview_preserved':True,'reference_as_texture':False,'building_changed':False},f,ensure_ascii=False,indent=2)
    print('WHOLE142_BOARDS_OK')


if __name__=='__main__':main()
