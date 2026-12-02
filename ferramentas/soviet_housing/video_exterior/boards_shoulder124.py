"""124 close-only trial comparison; full capture pipeline deliberately not run."""
from pathlib import Path
import hashlib,json,runpy
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment124';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    c=json.loads((OUT/'claim.json').read_text());p=OUT/'capture-grain/after/manifest.json';m=json.loads(p.read_text());control=json.loads(Path(m['control_manifest']).read_text());a,b=m['record']['renders'][0],control['record']['renders'][0]
    for row in (a,b):assert sha(row['path'])==row['sha256']
    assert a['camera_xyz']==b['camera_xyz'] and a['target_xyz']==b['target_xyz'];assert sha(m['record']['model'])==m['record']['model_sha256'];helper=runpy.run_path(str(Path(__file__).with_name('boards_polarity122.py')));make=helper['make'];make.__globals__['OUT']=OUT
    board=make('comparacao-transicao124.jpg',(1200,700),[('Referência — outra luz/perspectiva',Path(c['reference']),(60,100,620,1050)),('123 — bordas anteriores',Path(b['path']),(500,0,1200,900)),('124 — bordas rebaixadas',Path(a['path']),(500,0,1200,900))],['Mesmas cristas, posições, cores e luz. Apenas a altura das bordas foi reduzida.','Ganho de semelhança insuficiente: fragmentos continuam destacados/facetados. Teste não adotado.'],560)
    result={'board':board,'same_camera_light_actual_pair':True,'actual124closed_reimport':True,'general_render_executed':False,'visual_decision':'not_adopted_insufficient_fidelity_gain','generator_sha256':sha(__file__),'helper_path':str(Path(__file__).with_name('boards_polarity122.py')),'helper_sha256':sha(Path(__file__).with_name('boards_polarity122.py'))};q=OUT/'board124.json';assert not q.exists();q.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8');print('SHOULDER124_BOARD_OK',q)


if __name__=='__main__':main()
