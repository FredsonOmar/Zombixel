"""147 fixed-camera edge comparison, preserved originals and explicit limitations."""
from pathlib import Path
import hashlib,json,runpy
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment147';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    c=json.loads((OUT/'claim.json').read_text());before=json.loads(Path(c['source_capture']).read_text());after=json.loads((OUT/'capture-after/manifest.json').read_text());assert before['scene']==after['scene'];assert sha(c['reference'])==c['reference_sha256']
    for row in (before,after):assert sha(row['model'])==row['model_sha256'] and sha(row['render'])==row['render_sha256']
    make=runpy.run_path(str(Path(__file__).with_name('boards_polarity122.py')))['make'];make.__globals__['OUT']=OUT;boards=[]
    for name,size,crop in [('comparacao-borda147.jpg',(1600,700),None),('borda-detalhe147.jpg',(1200,700),(200,200,600,600))]:
        boards.append(make(name,size,[('Referência: região nítida',Path(c['reference']),(100,130,900,500)),('146: transição anterior',Path(before['render']),crop),('147: transição estreita',Path(after['render']),crop)],['Mesmo relevo nominal, grãos e mapas. Só a transição da borda mudou no A/B.','Não adotado: linhas mais marcadas, sem a borda rugosa da foto. Foto: outra luz e escala.'],560))
    report={'boards':boards,'generator_sha256':sha(__file__),'helper_sha256':sha(Path(__file__).with_name('boards_polarity122.py')),'same_scene_for_captured_models':True,'overview_shows_complete_model_perimeter':True,'reference_as_texture_or_height':False,'not_physical_depth_match':True,'building_changed':False,'preliminary_parent_visual_assessment':'Edge more marked but line/crack reading persists; not sufficient likeness; preserve as rejected trial, not new useful baseline.'}
    with (OUT/'boards147.json').open('x',encoding='utf-8') as f:json.dump(report,f,ensure_ascii=False,indent=2)
    print('EDGE147_BOARDS_OK')


if __name__=='__main__':main()
