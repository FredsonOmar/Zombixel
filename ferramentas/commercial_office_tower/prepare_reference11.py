"""Prepare the previously blocked finishing pass without touching native10."""
from pathlib import Path
import datetime
import hashlib
import json
import os
import shutil

ROOT = Path('C:/Projects/jogo godot 2')
OLD = ROOT / 'output/commercial-office-tower/revision-10-planar'
OUT = OLD.parent / 'revision-11-reference-finish'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    pin = json.loads((OLD / 'viewer-pin.json').read_text(encoding='utf8'))
    assert all(sha(OLD / 'project' / n) == h for n, h in pin['source_files'].items())
    blocked = json.loads((OLD / 'pending-reference-finish07/blocked.json').read_text(encoding='utf8'))
    for row in blocked['changes']:
        assert sha(OLD / 'pending-reference-finish07' / Path(row['path']).name) == row['pending_sha256']
    OUT.mkdir(exist_ok=False)
    owner = {'owner':'commercial-reference-finish11-20261118', 'authorization':'continuous va fazendo ate ficar bom; direct continuation after reboot', 'scope':'Isolated material/frames finishing and compact viewer; no source geometry, campaign, paid services or aesthetic approval', 'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(), 'hypothesis':'Neutral lighter frame finish, restrained mineral film/joints, same planar glass10 and same lighting/cameras improve reference fidelity without redesign.', 'reject':'Reject if frames become white graphic stripes, weathering appears procedural/dirty, or improvement is negligible. Preserve10.', 'predecessor':'native10 final-06; blocked07 prepared only; prior monotonic deadlines not reused after reboot'}
    (OUT/'ownership.json').write_text(json.dumps(owner,ensure_ascii=False,indent=2),encoding='utf8')
    project=OUT/'project'; project.mkdir()
    protected=json.loads((OLD/'preparation.json').read_text(encoding='utf8'))['protected']
    for name,h in pin['source_files'].items():
        src=OLD/'project'/name; dst=project/name
        if src.suffix in {'.glb','.png'}:
            os.link(src,dst)
        else:
            shutil.copy2(src,dst)
        assert sha(dst)==h
        protected[str(src)]=h
    for name in ['inspection.gd','surface_finish.gdshader']:
        shutil.copy2(OLD/'pending-reference-finish07'/name,project/name)
    text=(project/'project.godot').read_text(encoding='utf8').replace('vidro planar 10','acabamento de referencia 11').replace('commercial-office-inspection10','commercial-office-inspection11')
    (project/'project.godot').write_text(text,encoding='utf8')
    for name in ['controller.py','launch.py']:
        shutil.copy2(OLD/name,OUT/name)
    (OUT/'preparation.json').write_text(json.dumps({'protected':protected,'owner':owner,'old_viewer_pin_sha256':sha(OLD/'viewer-pin.json')},ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps({'created':str(OUT),'protected':len(protected)},ensure_ascii=False))


if __name__=='__main__': main()
