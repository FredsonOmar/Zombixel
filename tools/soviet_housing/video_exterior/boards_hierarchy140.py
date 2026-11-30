"""140 actual139/140captures, hierarchy comparison with visible patch boundary."""
from pathlib import Path
import hashlib,json,runpy
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment140';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    c=json.loads((OUT/'claim.json').read_text());before=json.loads(Path(c['source_delivery']).read_text())['capture'];after=json.loads((OUT/'capture-after/manifest.json').read_text());assert before['scene']==after['scene'];make=runpy.run_path(str(Path(__file__).with_name('boards_polarity122.py')))['make'];make.__globals__['OUT']=OUT
    for row in (before,after):assert sha(row['model'])==row['model_sha256'] and sha(row['render'])==row['render_sha256']
    boards=[]
    for name,crop,ref in [('comparacao-hierarquia140.jpg',(180,180,630,630),(650,300,1150,700)),('hierarquia-detalhe140.jpg',(290,280,530,510),(780,390,1040,640))]:
        boards.append(make(name,(1200,700),[('Referência: outra luz e escala',Path(c['reference']),ref),('139: pequenas placas',Path(before['render']),crop),('140: grãos menores + alguns grandes',Path(after['render']),crop)],['Mesmos triângulos, mapas, câmera e luz. Parte dos clastos dividida; soma nominal de áreas preservada.',
            'O núcleo mudou, mas o limite do patch e a diferença em relação ao entorno continuam visíveis.'],560))
    with (OUT/'boards140.json').open('x',encoding='utf-8') as f:json.dump({'boards':boards,'generator_sha256':sha(__file__),'helper_sha256':sha(Path(__file__).with_name('boards_polarity122.py')),'same_camera_light_raw128samples':True,'old_materials_maps_UV_indices_triangle_count_unchanged':True,'nominal_area_is_recipe_proxy_not_union_coverage':True,'patch_boundary_visible':True,'reference_used_as_texture':False,'building_changed':False},f,indent=2,ensure_ascii=False)
    print('HIERARCHY140_BOARDS_OK')


if __name__=='__main__':main()
