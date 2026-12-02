"""145 full-sample comparison and sequential shader-isolation diagnostics."""
from pathlib import Path
import hashlib,json,runpy
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment145';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    c=json.loads((OUT/'claim.json').read_text());prior=json.loads(Path(c['source_delivery']).read_text())['capture'];rows={case:json.loads((OUT/('capture-'+case)/'manifest.json').read_text()) for case in ('control_lowgrain145','candidate145','normaloff_diagnostic145','neutralcolor_diagnostic145')};make=runpy.run_path(str(Path(__file__).with_name('boards_polarity122.py')))['make'];make.__globals__['OUT']=OUT;reference=ROOT/'docs/main/references/soviet-buildings/user-plaster-granules134/user-close.png'
    for row in [prior]+list(rows.values()):assert row['scene']==prior['scene'] and sha(row['model'])==row['model_sha256'] and sha(row['render'])==row['render_sha256']
    boards=[]
    for name,crop in [('comparacao-hierarquia145.jpg',None),('hierarquia-detalhe145.jpg',(200,200,600,600))]:
        boards.append(make(name,(1600,700),[('Referência: outra luz e escala',reference,(650,300,1150,700)),('144: relevo anterior',Path(prior['render']),crop),('145 controle: grão reduzido',Path(rows['control_lowgrain145']['render']),crop),('145: massas + grão reduzido',Path(rows['candidate145']['render']),crop)],['Mesmo material e luz. 144 para145 muda duas escalas; controle para candidato isola as massas.', 'Massas amplas não recuperam a organização da referência; grãos individuais ainda dominam.'],560))
    boards.append(make('diagnostico-material145.jpg',(1200,700),[('Controle145: material original',Path(rows['control_lowgrain145']['render']),None),('Mesmo GLB: normal desligado',Path(rows['normaloff_diagnostic145']['render']),None),('Mesmo GLB: cor uniforme',Path(rows['neutralcolor_diagnostic145']['render']),None)],['Sequência: normal 1,65 para0; depois cor uniforme linear0,4. Roughness permanece.', 'Padrão persiste: evidência de forma geométrica, não correção estética nem novo GLB.'],560))
    with (OUT/'boards145.json').open('x',encoding='utf-8') as f:json.dump({'boards':boards,'generator_sha256':sha(__file__),'helper_sha256':sha(Path(__file__).with_name('boards_polarity122.py')),'same_scene_for_all_captures':True,'diagnostic_GLB_hash_same_as_control':all(rows[k]['model_sha256']==rows['control_lowgrain145']['model_sha256'] for k in ('normaloff_diagnostic145','neutralcolor_diagnostic145')),'overview_shows_real_model_perimeter':True,'diagnostic_not_fix_or_brightness_match':True,'reference_as_texture_or_height':False,'building_changed':False},f,ensure_ascii=False,indent=2)
    print('HIERARCHY145_BOARDS_OK')


if __name__=='__main__':main()