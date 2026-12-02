"""133 rejected local cap-facet comparison. No fidelity or user acceptance."""
from pathlib import Path
import hashlib,json,runpy
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment133'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    c=json.loads((OUT/'claim.json').read_text());d=json.loads(Path(c['source_delivery']).read_text());before=d['capture'];after=json.loads((OUT/'capture-after/manifest.json').read_text());assert before['scene']==after['scene']
    for row in (before,after):assert sha(row['model'])==row['model_sha256'] and sha(row['render'])==row['render_sha256']
    helper=runpy.run_path(str(Path(__file__).with_name('boards_polarity122.py')));make=helper['make'];make.__globals__['OUT']=OUT
    boards=[]
    for name,crop,ref in [('comparacao-faces133.jpg',(180,180,630,630),(400,470,650,730)),('faces-detalhe133.jpg',(290,280,530,510),(500,540,580,620))]:
        boards.append(make(name,(1200,700),[('Referência: outra luz e escala',Path(c['reference']),ref),('132: contorno refinado preservado',Path(before['render']),crop),('133: facetas artificiais, não adotado',Path(after['render']),crop)],['Mesma câmera, luz e material. O teste alterou só o interior de duas faces.',
            'As marcas em X não são convincentes. A referência ampliada não revela a microgeometria real.'],560))
    with (OUT/'boards133.json').open('x',encoding='utf-8') as f:json.dump({'boards':boards,'generator_sha256':sha(__file__),'helper_sha256':sha(Path(__file__).with_name('boards_polarity122.py')),'same_local_camera_light_raw128samples':True,'reference_native_detail':[80,80],'upscaling_not_additional_detail':True,'133_adopted':False,'building_changed':False},f,indent=2,ensure_ascii=False)
    print('LOCAL133_BOARDS_OK')


if __name__=='__main__':main()
