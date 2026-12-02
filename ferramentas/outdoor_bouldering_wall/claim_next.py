"""Exclusively reserve a distinct slatted rural store after current delivery."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re
ROOT=Path(__file__).resolve().parents[2];ID='rural_slatted_granary';OWNER='fountain-follow-on-slatted-granary'
def main():
    old=json.loads((ROOT/'output/outdoor-bouldering-wall/parent-delivery.json').read_text());assert old['passed']
    assert old['item']['sha256']=='4dc4c620e19913ad7ccb217ddadf1d5fdc14c7bf0c4c48aa504624c442e55c56'
    pattern=re.compile('rural_slatted_granary|corn.crib|espigueiro|armazém ripado|celeiro ripado',re.I)
    for root,glob in [(ROOT/'ferramentas','*.json'),(ROOT/'docs','*.md')]:
        for p in root.rglob(glob):
            if any(x in p.parts for x in ('node_modules','vendor','browser-profile')):continue
            assert not pattern.search(p.read_text(encoding='utf8')),'Potential competing target: '+str(p)
    assert not (ROOT/'assets/environment_3d'/ID).exists()
    folder=ROOT/'ferramentas'/ID;folder.mkdir(exist_ok=False)
    claim=dict(id=ID,owner=OWNER,label='Armazém rural ripado elevado',created_utc=datetime.now(timezone.utc).isoformat(),model='assets/environment_3d/rural_slatted_granary/armazem_ripado.glb',authorization='Standing continuous original local static structure production without intermediate review; no credits or gameplay integration',scope='One original small elevated rural slatted storage building, artistic envelope about 3.2 x 2.3 x 3.2 m revisable. Four grounded mineral footings, four short timber piers and two load beams, raised solid floor, full-height corner posts, visibly spaced vertical timber slats on four walls, one closed slatted front door panel, paired solid pitched-roof slopes with a supported ridge and eave beams. One static exterior composition with empty internal space, no authored interior props. Closed door not operable. No stairs, crops/grain contents, sacks, tools, animals, persons, landscape, signs/text/logos, plumbing, mechanical systems, animation, physics or gameplay. Original script-authored local Mixar/bpy geometry with appropriate existing verified wood maps or analytic matte timber/mineral/roof materials. No historical subtype, storage/ventilation/weatherproofing, load, engineering or safety certification. Distinct from existing solid-walled barn, silo, greenhouse and open firewood shelter.')
    p=folder/'ownership.json'
    with p.open('x',encoding='utf8') as f:json.dump(claim,f,ensure_ascii=False,indent=2)
    assert json.loads(p.read_text(encoding='utf8'))==claim
    with (folder/'production.json').open('x',encoding='utf8') as f:json.dump({**claim,'status':'claimed_production_pending','claim':p.relative_to(ROOT).as_posix(),'human_appearance_approved':False,'engine_integration':False},f,ensure_ascii=False,indent=2)
    out=ROOT/'output/rural-slatted-granary';out.mkdir(exist_ok=False);baseline={}
    for parent in [ROOT/'scripts',ROOT/'scenes',ROOT/'assets/environment_3d',ROOT/'ferramentas/catalog_ui']:
        for q in parent.rglob('*'):
            if q.is_file() and (parent.name!='environment_3d' or q.suffix=='.glb'):baseline[q.relative_to(ROOT).as_posix()]=hashlib.sha256(q.read_bytes()).hexdigest()
    for rel in ('project.godot','ferramentas/review_glock19.py'):baseline[rel]=hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()
    (out/'protected-baseline.json').write_text(json.dumps(baseline,indent=2),encoding='utf8')
    print(json.dumps(dict(id=ID,owner=OWNER,claim_readback=json.loads(p.read_text(encoding='utf8'))==claim,baseline_files=len(baseline))))
if __name__=='__main__':main()
