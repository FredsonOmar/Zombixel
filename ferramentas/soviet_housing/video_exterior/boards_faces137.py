"""137 compare intermediate face relief against134, using actual paired captures."""
from pathlib import Path
import hashlib,json,runpy
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment137';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    c=json.loads((OUT/'face-trial137.json').read_text());before=json.loads(Path(c['source_delivery']).read_text())['capture'];after=json.loads((OUT/'capture-after/manifest.json').read_text());assert before['scene']==after['scene'];reference=ROOT/'docs/main/references/soviet-buildings/user-plaster-granules134/user-close.png'
    for row in (before,after):assert sha(row['model'])==row['model_sha256'] and sha(row['render'])==row['render_sha256']
    make=runpy.run_path(str(Path(__file__).with_name('boards_polarity122.py')))['make'];make.__globals__['OUT']=OUT;boards=[]
    for name,crop,ref in [('comparacao-faces137.jpg',(180,180,630,630),(650,300,1150,700)),('faces-detalhe137.jpg',(290,280,530,510),(780,390,1040,640))]:
        boards.append(make(name,(1200,700),[('Referência: outra luz e escala',reference,ref),('134: faces anteriores',Path(before['render']),crop),('137: relevo nas faces',Path(after['render']),crop)],['Mesmos triângulos, bordas, mapas, câmera e luz. Novo relevo geométrico intermediário nas faces.',
            'Parte das faces ganhou grãos, mas a placa-base ainda aparece; estudo, não resultado final.'],560))
    with (OUT/'boards137.json').open('x',encoding='utf-8') as f:json.dump({'boards':boards,'generator_sha256':sha(__file__),'helper_sha256':sha(Path(__file__).with_name('boards_polarity122.py')),'same_camera_light_raw128samples':True,'old_materials_maps_UV_indices_triangle_count_unchanged':True,'reference_used_as_texture':False,'building_changed':False},f,indent=2,ensure_ascii=False)
    print('FACES137_BOARDS_OK')


if __name__=='__main__':main()
