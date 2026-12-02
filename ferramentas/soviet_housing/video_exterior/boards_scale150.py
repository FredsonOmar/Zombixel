"""150 primary134, frozen149 and smaller-grain candidate in matched presentation."""
from pathlib import Path
import hashlib,json,runpy
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment150';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    c=json.loads((OUT/'claim.json').read_text());prior=json.loads(Path(c['source_capture']).read_text());after=json.loads((OUT/'capture-after/manifest.json').read_text());assert sha(c['primary_reference'])==c['primary_reference_sha256'];assert prior['scene']==after['scene']
    for row in (prior,after):assert sha(row['model'])==row['model_sha256'] and sha(row['render'])==row['render_sha256']
    make=runpy.run_path(str(Path(__file__).with_name('boards_polarity122.py')))['make'];make.__globals__['OUT']=OUT;boards=[]
    for name,crop,refcrop in [('comparacao-grao150.jpg',None,None),('grao-detalhe150.jpg',(200,200,600,600),(650,300,1150,700))]:
        boards.append(make(name,(1200,700),[('134: alvo principal',Path(c['primary_reference']),refcrop),('149: grãos anteriores',Path(prior['render']),crop),('150: grãos menores',Path(after['render']),crop)],['Mesmos corpos149, substrato, mapas, câmera e luz; grãos menores em largura e altura.','Dois filhos por grão, área nominal conservada; não prova cobertura física. Foto: outra luz/escala.'],560))
    with (OUT/'boards150.json').open('x',encoding='utf-8') as f:json.dump({'boards':boards,'generator_sha256':sha(__file__),'helper_sha256':sha(Path(__file__).with_name('boards_polarity122.py')),'primary134_only_appearance_reference':True,'same_scene':True,'whole_model_perimeter_in_overview':True,'not_radius_only_change_count_centers_and_height_also_change':True,'appearance_approved':False,'engine_integrated':False},f,ensure_ascii=False,indent=2)
    print('SCALE150_BOARDS_OK')


if __name__=='__main__':main()
