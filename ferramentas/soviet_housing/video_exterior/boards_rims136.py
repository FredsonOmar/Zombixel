"""136 fixed-camera rim-only comparison; not a new geometry generation."""
from pathlib import Path
import hashlib,json,runpy
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment136';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    c=json.loads((OUT/'claim.json').read_text());before=json.loads(Path(c['source_delivery']).read_text())['capture'];after=json.loads((OUT/'capture-after/manifest.json').read_text());assert before['scene']==after['scene']
    for row in (before,after):assert sha(row['model'])==row['model_sha256'] and sha(row['render'])==row['render_sha256']
    make=runpy.run_path(str(Path(__file__).with_name('boards_polarity122.py')))['make'];make.__globals__['OUT']=OUT
    boards=[]
    for name,crop,ref in [('comparacao-contornos136.jpg',(180,180,630,630),(650,300,1150,700)),('contornos-detalhe136.jpg',(290,280,530,510),(780,390,1040,640))]:
        boards.append(make(name,(1200,700),[('Referência: outra luz e escala',Path(c['reference']),ref),('134: contornos anteriores',Path(before['render']),crop),('136: três contornos irregulares',Path(after['render']),crop)],['Mesmos 368.000 triângulos, mapas, câmera e luz. Mudaram bordas de três lascas, não o grão fino.',
            'Estudo isolado: as faces ainda parecem placas lisas; não aplicado ao prédio nem aprovado.'],560))
    p=OUT/'boards136.json'
    with p.open('x',encoding='utf-8') as f:json.dump({'boards':boards,'generator_sha256':sha(__file__),'helper_sha256':sha(Path(__file__).with_name('boards_polarity122.py')),'same_camera_light_raw128samples':True,'old_materials_maps_UV_indices_triangle_count_unchanged':True,'reference_used_as_texture':False,'building_changed':False},f,indent=2,ensure_ascii=False)
    print('RIMS136_BOARDS_OK',p)


if __name__=='__main__':main()
