"""151 height-only restoration comparison against fixed150 and primary134."""
from pathlib import Path
import hashlib,json,runpy
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment151';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    c=json.loads((OUT/'claim.json').read_text());prior=json.loads(Path(c['source_capture']).read_text());after=json.loads((OUT/'capture-after/manifest.json').read_text());assert sha(c['primary_reference'])==c['primary_reference_sha256'];assert prior['scene']==after['scene']
    for row in (prior,after):assert sha(row['model'])==row['model_sha256'] and sha(row['render'])==row['render_sha256']
    make=runpy.run_path(str(Path(__file__).with_name('boards_polarity122.py')))['make'];make.__globals__['OUT']=OUT;boards=[]
    for name,crop,refcrop in [('comparacao-altura151.jpg',None,None),('altura-detalhe151.jpg',(200,200,600,600),(650,300,1150,700))]:
        boards.append(make(name,(1200,700),[('134: alvo principal',Path(c['primary_reference']),refcrop),('150: altura reduzida',Path(prior['render']),crop),('151: altura restaurada',Path(after['render']),crop)],['Mesma largura, centros e número de grãos150; só sua altura nominal foi restaurada.','Corpos149, substrato, material, câmera e luz iguais. Foto: outra luz/escala; estudo não aprovado.'],560))
    with (OUT/'boards151.json').open('x',encoding='utf-8') as f:json.dump({'boards':boards,'generator_sha256':sha(__file__),'helper_sha256':sha(Path(__file__).with_name('boards_polarity122.py')),'primary134_only_appearance_reference':True,'same_scene':True,'whole_model_perimeter_in_overview':True,'only_recipe_height_changes_from150':True,'not_uniform_displacement_or_normal_strength_change':True,'appearance_approved':False,'engine_integrated':False},f,ensure_ascii=False,indent=2)
    print('HEIGHT151_BOARDS_OK')


if __name__=='__main__':main()
