"""Create a separate reflection10 study; never replace previous deliverables."""
from pathlib import Path
import datetime
import hashlib
import json
import os
import shutil

ROOT = Path('C:/Projects/jogo godot 2')
OUT = ROOT / 'output/commercial-office-tower/revision-10-planar'
SOURCE = ROOT / 'output/commercial-office-tower/revision-09/godot-inspection'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    OUT.mkdir(exist_ok=False)
    owner = {
        'owner': 'commercial-planar10-20261118',
        'authorization': 'va fazendo ate ficar bom',
        'scope': 'Continuous local glass/material refinement in isolated inspection; preserve architecture and production/campaign; no paid services or user aesthetic acceptance.',
        'utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'hypothesis': 'A mirrored-camera reflection of the actual existing context, with reduced coated-glass transmission, can give recognizable reflected silhouettes and subordinate the simplified interior. Resolution-only cubemap tuning is closed.',
        'acceptance': 'Visible improvement against selected finish reference in facade and corner views; no texture feedback, detached reflection, lost framing or changed model geometry. Native inputs, restoration and lifecycle remain required.',
        'rejection': 'Reject if interior still dominates, reflection is a featureless band, or projection is visibly detached. Do not equate GREEN with aesthetic approval.',
        'max_artistic_trials': 3,
    }
    (OUT / 'ownership.json').write_text(json.dumps(owner, ensure_ascii=False, indent=2), encoding='utf8')
    project = OUT / 'project'
    project.mkdir()
    records = {}
    for p in SOURCE.iterdir():
        if not p.is_file() or p.suffix in {'.import', '.uid'} or p.name in {'inspection.gd', 'project.godot'}:
            continue
        if p.suffix not in {'.glb', '.png', '.gd', '.gdshader', '.tres', '.tscn'}:
            continue
        dest = project / p.name
        if p.suffix in {'.glb', '.png'}:
            os.link(p, dest)
            assert os.path.samefile(p, dest)
            method = 'hardlink read-only consumer'
        else:
            shutil.copy2(p, dest)
            method = 'byte-exact private copy'
        assert sha(p) == sha(dest)
        records[p.name] = {'source': str(p), 'sha256': sha(p), 'method': method}
    base = project / 'base.gd'
    before = base.read_bytes()
    anchor = b'    get_tree().quit(0 if failures == 0 else 1)'
    assert before.count(anchor) == 1
    after = before.replace(anchor, b'    await _finish_qa(failures)')
    after += b'\n\nfunc _finish_qa(failures: int) -> void:\n    get_tree().quit(0 if failures == 0 else 1)\n'
    base.write_bytes(after)
    assert after.replace(b'    await _finish_qa(failures)', anchor).removesuffix(b'\n\nfunc _finish_qa(failures: int) -> void:\n    get_tree().quit(0 if failures == 0 else 1)\n') == before
    project_text = (SOURCE / 'project.godot').read_text(encoding='utf8')
    project_text = project_text.replace('Edificio comercial - reflexos com entorno 09', 'Edificio comercial - vidro planar 10')
    project_text = project_text.replace('commercial-office-inspection09', 'commercial-office-inspection10')
    (project / 'project.godot').write_text(project_text, encoding='utf8')
    protected = json.loads((OUT.parent / 'revision-09/contract.json').read_text(encoding='utf8'))['protected']
    # The exact existing09 source/captures and current study are also protected.
    for p in SOURCE.iterdir():
        if p.is_file() and p.suffix in {'.gd', '.gdshader', '.godot', '.tscn', '.tres', '.glb'}:
            protected[str(p)] = sha(p)
    (OUT / 'preparation.json').write_text(json.dumps({'owner': owner, 'reused': records, 'private_base_adapter_sha256': sha(base), 'protected': protected}, ensure_ascii=False, indent=2), encoding='utf8')
    print(json.dumps({'created': str(OUT), 'reused_files': len(records), 'protected_files': len(protected)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
