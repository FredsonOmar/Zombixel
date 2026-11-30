"""134 comparison uses new user reference; original132 and finish-only134 same geometry."""
from pathlib import Path
import hashlib,json,runpy
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment134'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    c=json.loads((OUT/'claim.json').read_text());before=json.loads(Path(c['source_delivery']).read_text())['capture'];after=json.loads((OUT/'capture-after/manifest.json').read_text());assert before['scene']==after['scene']
    for row in (before,after):assert sha(row['model'])==row['model_sha256'] and sha(row['render'])==row['render_sha256']
    helper=runpy.run_path(str(Path(__file__).with_name('boards_polarity122.py')));make=helper['make'];make.__globals__['OUT']=OUT
    boards=[]
    for name,crop,ref in [('comparacao-granulacao134.jpg',(180,180,630,630),(650,300,1150,700)),('granulo-detalhe134.jpg',(290,280,530,510),(780,390,1040,640))]:
        boards.append(make(name,(1200,700),[('Nova referência: outra luz/escala',Path(c['reference']),ref),('132: geometria e acabamento anterior',Path(before['render']),crop),('134: grão fino no mapa de normais',Path(after['render']),crop)],['Geometria, cor, rugosidade, câmera e luz iguais. Mudou o sombreado fino deste trecho.',
            'O mapa de normais não acrescenta volume, silhueta nem sombras próprias aos pequenos grãos.'],560))
    with (OUT/'boards134.json').open('x',encoding='utf-8') as f:json.dump({'boards':boards,'generator_sha256':sha(__file__),'helper_sha256':sha(Path(__file__).with_name('boards_polarity122.py')),'same_geometry_camera_light_raw128samples':True,'new_reference_preserved':True,'reference_photo_not_used_as_texture':True,'normal_only_not_microgeometry':True,'building_changed':False},f,indent=2,ensure_ascii=False)
    print('GRAIN134_BOARDS_OK')


if __name__=='__main__':main()
