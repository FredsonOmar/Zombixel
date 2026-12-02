"""138 actual replacement-study comparisons against134 under matched presentation."""
from pathlib import Path
import hashlib,json,runpy
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment138';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    c=json.loads((OUT/'claim.json').read_text());before=json.loads(Path(c['source_delivery']).read_text())['capture'];after=json.loads((OUT/'capture-after/manifest.json').read_text());assert before['scene']==after['scene'];make=runpy.run_path(str(Path(__file__).with_name('boards_polarity122.py')))['make'];make.__globals__['OUT']=OUT
    for row in (before,after):assert sha(row['model'])==row['model_sha256'] and sha(row['render'])==row['render_sha256']
    boards=[]
    for name,crop,ref in [('comparacao-fragmentacao138.jpg',(180,180,630,630),(650,300,1150,700)),('fragmentacao-detalhe138.jpg',(290,280,530,510),(780,390,1040,640))]:
        boards.append(make(name,(1200,700),[('Referência: outra luz e escala',Path(c['reference']),ref),('134: placas originais',Path(before['render']),crop),('138: placas substituídas',Path(after['render']),crop)],['Mesmos triângulos, mapas, câmera e luz. Quatro contribuições grandes substituídas por fragmentos.',
            'Mudança somente no núcleo: ainda há grupos isolados, faces regulares e entorno diferente da referência.'],560))
    with (OUT/'boards138.json').open('x',encoding='utf-8') as f:json.dump({'boards':boards,'generator_sha256':sha(__file__),'helper_sha256':sha(Path(__file__).with_name('boards_polarity122.py')),'same_camera_light_raw128samples':True,'old_materials_maps_UV_indices_triangle_count_unchanged':True,'reference_used_as_texture':False,'building_changed':False},f,indent=2,ensure_ascii=False)
    print('REPLACE138_BOARDS_OK')


if __name__=='__main__':main()
