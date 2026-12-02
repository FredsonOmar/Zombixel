"""146 connected surface pair and preserved144, full unit and detail."""
from pathlib import Path
import hashlib,json,runpy
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment146';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    c=json.loads((OUT/'claim.json').read_text());prior=json.loads(Path(c['source_delivery']).read_text())['capture'];rows={case:json.loads((OUT/('capture-'+case)/'manifest.json').read_text()) for case in ('control_lowgrain146','candidate146')};make=runpy.run_path(str(Path(__file__).with_name('boards_polarity122.py')))['make'];make.__globals__['OUT']=OUT;reference=ROOT/'docs/main/references/soviet-buildings/user-plaster-granules134/user-close.png'
    for row in [prior]+list(rows.values()):assert row['scene']==prior['scene'] and sha(row['model'])==row['model_sha256'] and sha(row['render'])==row['render_sha256']
    boards=[]
    for name,crop in [('comparacao-superficie146.jpg',None),('superficie-detalhe146.jpg',(200,200,600,600))]:
        boards.append(make(name,(1600,700),[('Referência: outra luz e escala',reference,(650,300,1150,700)),('144: grãos dominantes',Path(prior['render']),crop),('146 controle: relevo reduzido',Path(rows['control_lowgrain146']['render']),crop),('146: superfícies conectadas',Path(rows['candidate146']['render']),crop)],['Controle e candidato: mesmo grão reduzido, mapas, câmera e luz. Só o candidato tem bordas amplas.', 'Formas conectadas foram exportadas, mas o ganho visual é insuficiente; não substitui144.'],560))
    with (OUT/'boards146.json').open('x',encoding='utf-8') as f:json.dump({'boards':boards,'generator_sha256':sha(__file__),'helper_sha256':sha(Path(__file__).with_name('boards_polarity122.py')),'same_scene_for_all_captures':True,'overview_shows_real_model_perimeter':True,'reference_as_texture_or_height':False,'not_physical_depth_match':True,'building_changed':False},f,ensure_ascii=False,indent=2)
    print('CONNECTED146_BOARDS_OK')


if __name__=='__main__':main()