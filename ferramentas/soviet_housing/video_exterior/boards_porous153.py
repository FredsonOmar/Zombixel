"""153 compare porous faces with current1983x793reference, not former134target."""
from pathlib import Path
import hashlib,json,runpy
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment153';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    c=json.loads((OUT/'claim.json').read_text());control=json.loads(Path(c['source_capture']).read_text());after=json.loads((OUT/'capture-after/manifest.json').read_text());assert control['scene']==after['scene'];assert sha(c['primary_reference'])==c['primary_reference_sha256']
    for row in (control,after):assert sha(row['model'])==row['model_sha256'] and sha(row['render'])==row['render_sha256']
    make=runpy.run_path(str(Path(__file__).with_name('boards_polarity122.py')))['make'];make.__globals__['OUT']=OUT;boards=[]
    for name,crop,refcrop in [('comparacao-poros153.jpg',None,(0,0,1200,793)),('poros-detalhe153.jpg',(200,200,600,600),(150,100,950,750))]:
        boards.append(make(name,(1200,700),[('Sua foto: alvo atual',Path(c['primary_reference']),refcrop),('151: controle preservado',Path(control['render']),crop),('153: faces porosas',Path(after['render']),crop)],['Corposmacro preservados; menos grão saliente + cavidades geométricas autorais.','Mesmos material/câmera/luz/malha. Foto com ângulo/luz/escala diferentes; não aprovação.'],560))
    with (OUT/'boards153.json').open('x',encoding='utf-8') as f:json.dump({'boards':boards,'generator_sha256':sha(__file__),'helper_sha256':sha(Path(__file__).with_name('boards_polarity122.py')),'current_user_reference_sha256':c['primary_reference_sha256'],'same151scene':True,'appearance_approved':False,'engine_integrated':False},f,ensure_ascii=False,indent=2)
    print('POROUS153_BOARDS_OK')


if __name__=='__main__':main()
