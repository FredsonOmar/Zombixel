"""126 actual close comparison; trial retained, not adopted as fidelity fix."""
from pathlib import Path
import hashlib,json,runpy
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment126';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    c=json.loads((OUT/'claim.json').read_text());m=json.loads((OUT/'capture-grain/after/manifest.json').read_text());old=json.loads(Path(m['control_manifest']).read_text());a,b=m['record']['renders'][0],old['record']['renders'][0]
    for row in (a,b):assert sha(row['path'])==row['sha256']
    assert a['camera_xyz']==b['camera_xyz'] and a['target_xyz']==b['target_xyz'];assert sha(m['record']['model'])==m['record']['model_sha256'];helper=runpy.run_path(str(Path(__file__).with_name('boards_polarity122.py')));make=helper['make'];make.__globals__['OUT']=OUT
    board=make('comparacao-agregado126.jpg',(1200,700),[('Referência — outra luz/perspectiva',Path(c['reference']),(60,100,620,1050)),('125 — relevo anterior',Path(b['path']),(500,0,1200,900)),('126 — agregados ampliados',Path(a['path']),(500,0,1200,900))],['Mesma base contínua, cor e luz. Agregados maiores/mais salientes e cristas menos suavizadas.','O relevo aparece mais, mas ainda é macio e diferente da referência. Estudo não adotado como solução.'],560)
    q=OUT/'board126.json';assert not q.exists();q.write_text(json.dumps({'board':board,'same_camera_light_pair':True,'actual126closed_reimport':True,'general_render_executed':False,'visual_decision':'not_adopted_as_fidelity_fix','generator_sha256':sha(__file__),'helper_sha256':sha(Path(__file__).with_name('boards_polarity122.py'))},indent=2,ensure_ascii=False),encoding='utf-8');print('COARSE126_BOARD_OK',q)


if __name__=='__main__':main()
