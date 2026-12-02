"""130 render-quality and morphology diagnostic boards; no new geometry."""
from pathlib import Path
import hashlib,json,runpy
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment130'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    c=json.loads((OUT/'render-diagnostic-claim.json').read_text())
    control=json.loads(Path(c['control_render_manifest']).read_text())
    raw32=json.loads((OUT/'capture-quality130_raw32/manifest.json').read_text())
    raw128=json.loads((OUT/'capture-quality130_raw128/manifest.json').read_text())
    for row in (control,raw32,raw128):
        assert sha(row['model'])==row['model_sha256'];assert sha(row['render'])==row['render_sha256']
    assert control['scene']==raw32['scene'];modified=dict(raw128['scene']);modified['samples']=32;assert modified==control['scene']
    parent=json.loads((OUT/'claim.json').read_text());ref=Path(parent['regions'][0]['source'])
    helper=runpy.run_path(str(Path(__file__).with_name('boards_polarity122.py')));make=helper['make'];make.__globals__['OUT']=OUT
    crop=(420,350,700,630)
    boards=[make('comparacao-detalhe-render130.jpg',(1200,700),[('Referência: outra luz/perspectiva',ref,(400,470,650,730)),('129: 32 amostras, com denoise',Path(control['render']),crop),('129: 128 amostras, sem denoise',Path(raw128['render']),crop)],['Mesmo GLB, câmera, luz e materiais nos dois renders. Não é uma nova malha130.','Amostragem e remoção de ruído afetam a leitura fina; formas em placa continuam presentes.'],560),
            make('controle-denoise32-130.jpg',(1200,700),[('129: 32 amostras, com denoise',Path(control['render']),crop),('129: 32 amostras, sem denoise',Path(raw32['render']),crop)],['Controle de uma única opção: remoção de ruído ligada/desligada, mantendo 32 amostras.','A imagem sem denoise contém ruído Monte Carlo; maior contraste não comprova mais detalhe.'],560)]
    with (OUT/'boards130.json').open('x',encoding='utf-8') as f:json.dump({'boards':boards,'generator_sha256':sha(__file__),'helper_sha256':sha(Path(__file__).with_name('boards_polarity122.py')),'new_geometry':False,'same_model_sha256':control['model_sha256']},f,indent=2,ensure_ascii=False)
    print('QUALITY130_BOARDS_OK')


if __name__=='__main__':main()
