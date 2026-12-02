"""148 matched oblique A/B, explicit trial status and whole-sample overview."""
from pathlib import Path
import hashlib,json,runpy
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment148';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    c=json.loads((OUT/'claim.json').read_text());before=json.loads(Path(c['source_capture']).read_text());after=json.loads((OUT/'capture-after/manifest.json').read_text());assert before['scene']==after['scene'];assert sha(c['reference'])==c['reference_sha256']
    for row in (before,after):assert sha(row['model'])==row['model_sha256'] and sha(row['render'])==row['render_sha256']
    make=runpy.run_path(str(Path(__file__).with_name('boards_polarity122.py')))['make'];make.__globals__['OUT']=OUT;boards=[]
    for name,crop in [('comparacao-cristas148.jpg',None),('cristas-detalhe148.jpg',(200,300,510,600))]:
        boards.append(make(name,(1200,700),[('Referência: região em foco',Path(c['reference']),(100,130,900,500)),('147: borda contínua',Path(before['render']),crop),('148: borda interrompida',Path(after['render']),crop)],['Mesma altura nominal, grão, material, câmera e luz. Só alternam os perfis locais da borda.','Interromper a linha não recuperou a crosta rugosa;148não adotado. Foto: outra luz e escala.'],560))
    with (OUT/'boards148.json').open('x',encoding='utf-8') as f:json.dump({'boards':boards,'generator_sha256':sha(__file__),'helper_sha256':sha(Path(__file__).with_name('boards_polarity122.py')),'same_scene_for_models':True,'overview_shows_complete_model_perimeter':True,'reference_as_texture_or_height':False,'not_physical_depth_match':True,'building_changed':False,'parent_visual_assessment':'Interrupted steep sections alter the lines locally but retain flat, line-like organization; not an adequate rough-crust reconstruction.'},f,ensure_ascii=False,indent=2)
    print('CREST148_BOARDS_OK')


if __name__=='__main__':main()
