"""139 distribution-only child-recipe comparison, actual138/139captures."""
from pathlib import Path
import hashlib,json,runpy
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment139';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    c=json.loads((OUT/'claim.json').read_text());before=json.loads(Path(c['source_delivery']).read_text())['capture'];after=json.loads((OUT/'capture-after/manifest.json').read_text());assert before['scene']==after['scene'];make=runpy.run_path(str(Path(__file__).with_name('boards_polarity122.py')))['make'];make.__globals__['OUT']=OUT
    for row in (before,after):assert sha(row['model'])==row['model_sha256'] and sha(row['render'])==row['render_sha256']
    boards=[]
    for name,crop,ref in [('comparacao-distribuicao139.jpg',(180,180,630,630),(650,300,1150,700)),('distribuicao-detalhe139.jpg',(290,280,530,510),(780,390,1040,640))]:
        boards.append(make(name,(1200,700),[('Referência: outra luz e escala',Path(c['reference']),ref),('138: grupos anteriores',Path(before['render']),crop),('139: mesmos 85, redistribuídos',Path(after['render']),crop)],['Mesmos perfis, alturas nominais, triângulos, mapas e luz. Novos centros; teto de altura agora global.',
            'Menos ilhas internas, mas o limite do patch e a aparência de pequenas placas continuam visíveis.'],560))
    with (OUT/'boards139.json').open('x',encoding='utf-8') as f:json.dump({'boards':boards,'generator_sha256':sha(__file__),'helper_sha256':sha(Path(__file__).with_name('boards_polarity122.py')),'same_camera_light_raw128samples':True,'old_materials_maps_UV_indices_triangle_count_unchanged':True,'same85clast_shapes_only_centers_changed':True,'ceiling_changed_from_old_pointwise_to_global_peak':True,'reference_used_as_texture':False,'building_changed':False},f,indent=2,ensure_ascii=False)
    print('SPREAD139_BOARDS_OK')


if __name__=='__main__':main()
