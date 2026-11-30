"""Finish122 presentation without overwriting the earlier close-only boards."""
from pathlib import Path
import hashlib,json,runpy
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment122';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    oldpath=OUT/'boards122.json';old=json.loads(oldpath.read_text());helper=runpy.run_path(str(Path(__file__).with_name('boards_polarity122.py')));p=OUT/'capture-general/after/manifest.json';m=json.loads(p.read_text());control=json.loads(Path(m['control_manifest']).read_text());a,b=m['record']['renders'][0],control['record']['renders'][0];assert a['camera_xyz']==b['camera_xyz'] and a['target_xyz']==b['target_xyz']
    for row in (a,b):assert sha(row['path'])==row['sha256']
    assert sha(m['record']['model'])==m['record']['model_sha256'];board=helper['make']('contexto-polaridade122.jpg',(1200,570),[('121 — sinal anterior',Path(b['path']),None),('122 — sinal vertical corrigido',Path(a['path']),None)],['Mesma geometria, cor, força e iluminação. Mudou só o sinal vertical do normal do reboco.','Janela e peitoril aprovados intactos. Ainda não reproduz a projeção e oclusão da referência.'],432)
    for entry in old['boards']:assert sha(entry['path'])==entry['sha256']
    result={'boards':[*old['boards'],board],'prior_close_boards':str(oldpath),'prior_close_boards_sha256':sha(oldpath),'same_camera_light_both_actual_pairs':True,'actual122closed_reimport':True,'general_view_rendered':True,'synthetic_control_separate_from_actual_model':True,'generator_sha256':sha(__file__),'helper_sha256':sha(Path(__file__).with_name('boards_polarity122.py'))};q=OUT/'boards-final122.json';assert not q.exists();q.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8');print('GENERAL122_FINAL_BOARD_OK',q)


if __name__=='__main__':main()
