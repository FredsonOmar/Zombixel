"""Presentation only: side-angle view of the frozen corrected entrance GLB."""
from pathlib import Path
import array, hashlib, json, math, os
ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / 'output/soviet-housing-video-exterior/review-65/entry-scratch-cleanup120/corrected/side-review120'
OUT = BASE
POINTER = ROOT / 'docs/main/references/soviet-buildings/entry-scratch-cleanup120.json'
CORE = Path(__file__).with_name('render_stair_column_fit120.py')
SOURCE_CLAIM = ROOT / 'output/soviet-housing-video-exterior/review-65/stair-column-fit120/render-claim.json'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(CORE) == 'a0d71e58b247fbbb4ac5d33df99f1d88a935cc9f16f1b68760492f356d687387'


def preflight():
    assert not (OUT / 'capture-lateral').exists(), 'Fresh side capture required'
    pointer = json.loads(POINTER.read_text())
    assert pointer['owner'] == 'soviet-housing-conversation-video-exterior'
    assert pointer['model_sha256'] == '83d95e93114c29568827efc38b3ba1f6f2b529550c88f9332c1dc94a5dbb9253'
    assert sha(pointer['model']) == pointer['model_sha256']
    claim = json.loads(SOURCE_CLAIM.read_text())
    claim['model'] = pointer['model']
    claim['model_sha256'] = pointer['model_sha256']
    for path, digest in list(claim['protected_models'].items()) + [
        (claim['active_choice'], claim['active_choice_sha256']),
        (claim['selection_registry'], claim['selection_registry_sha256']),
        (claim['refinement_stop_record'], claim['refinement_stop_record_sha256']),
        ('C:/Projects/regression-automation/state/STOP', claim['central_STOP_sha256']),
    ]:
        assert sha(path) == digest, path
    return claim, ['lateral']


code = CORE.read_text(encoding='utf-8')
code = code[code.index('def main():'):]
replacements = {
    "viewdefs={'colunas':((7.5,-4.5,1.7),(0,-1,0),(1280,1100),5.2),'encontro':((7.5,-5.1,.65),(.12,-1,.14),(1200,850),4.4)}":
        "viewdefs={'lateral':((7.5,-5.2,1.75),(-1,-.55,.05),(1300,1100),5.2)}",
    "points=[target+Vector((x,0,z)) for x in (-scale*.40,scale*.40) for z in (-scale*size[1]/size[0]*.40,scale*size[1]/size[0]*.40)]":
        "points=[Vector((x,y,z)) for x in (5.65,9.35) for y in (-6.1,-4.4) for z in (0.,3.5)]",
    "'claim_sha256':sha(BASE/'render-claim.json')":
        "'claim_sha256':sha(POINTER),'core_sha256':sha(CORE),'source_claim_sha256':sha(SOURCE_CLAIM),'scope':'Presentation-only left side-oblique entrance view. Frozen model, no asset or material edits.'",
}
for before, after in replacements.items():
    assert code.count(before) == 1, before
    code = code.replace(before, after)
exec(compile(code, str(CORE), 'exec'), globals())
