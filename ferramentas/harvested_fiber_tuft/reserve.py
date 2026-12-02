"""Reserve one loose harvested-fiber tuft visual, no source plant selection."""
from pathlib import Path
import hashlib,json,uuid
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/harvested-fiber-tuft'
ASSET='harvested_fiber_tuft'
OWNER='fuel-market-urban-industrial-follow-on'
SCOPE='Backlog Fibra colhida ONLY: ONE loose extracted plantlike fiber TUFT VISUALresource,9separate narrow wavy tapered solid strips laid nexttoeachother on authoringdatum. NOT plant/leaves/speciesselection/harvestableplant or finishedrope/knottedbundle/sticks. LocaloriginalMixar/bpy no services/credits. Exactly9closed outward meshes fiber_01..fiber_09. Independent artistZup formula for strip i=0..8: L=.150-.006*(i%3),xoffset=.003*((i%3)-1),baseY=.0045*(i-4). Nine sections k=0..8,t=k/8,x=xoffset+(t-.5)*L,y=baseY+.00065*sin(pi*(t+.15*i)),z=.0006. Eight crossanglesphi=2*pi*j/8 at eachsection; taper=.35 at k0or8,.75atk1or7,1other; vertex=(x,y+.0015*taper*cos(phi),.0006+.0006*taper*sin(phi)); connect adjacentsectionswith closedoutwardflatfaces andfilledends. Cross sections inYZ plane, longaxesX, no interpenetratingstrandtwist. Middle undersidevertices k2..6 j6datum0;endsslightlyliftedbytaperintended,not entirestrip continuouslysupported. Adjacentstrip centerseparation.0045 withmaxwave1.3mm andwidth3mm leave at least.2mm positiveYgap (actual verify). Maxheight.0012m,artistwidth~.04,length~.156 revisionsonlyifvisualneed,noinflateheightforrender. Two analytical matte straw colors: eveni Pale fiber analytical(.48,.36,.19,1),oddi Dark fiber analytical(.31,.245,.14,1),metal0roughness.94,0images. Thin wavy taper/fibrous silhouette broadstylizedstrands not microscopic strands or anatomicalspeciesclaim. No wraps/ties/bands/cloth/rope/leafbase/labels/text/logos/symbols/decor/noexternaltextures. No plant-species selection;actualharvestableplant/backlogFibra vegetal remainsunset. Independent nominalsurface/topology/strandseparation/datum to be validated,parentQA. Do not mergeinto3Dplane/alpha cards or continuous flatmat. One resourcegroupnot9inventoryitems/quantity/mass/recipeyield. No physics/nav/collision/animation/harvest/ropefabrication/lootregistration/icon/Godot/regression/gameplay/safety/strength/manufacturingcertification. STOP/handoff/journal/previousmodelsunchanged;humanaesthetic/icon/engineintegrationpending.'
AUTH='Standing faça sem parar; sequential original local Mixar/bpy without intermediate approval; no aesthetic acceptance or external credits/gameplay/engine permission.'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def exclusive(p,d):
    with p.open('x',encoding='utf8') as f:json.dump(d,f,indent=2,ensure_ascii=False);f.write('\n')
def main():
    assert Path('C:/Projects/regression-automation/state/STOP').is_file()
    previous=json.loads((ROOT/'output/rare-cure-vial/delivery.json').read_text(encoding='utf8'))
    assert previous['state']=='visual_resource_delivered_human_engine_integration_pending' and sha(ROOT/previous['model'])==previous['sha256']
    assert not (ROOT/'assets/environment_3d'/ASSET).exists() and not OUT.exists() and not (HERE/'production.json').exists()
    claim={'asset_id':ASSET,'owner':OWNER,'token':uuid.uuid4().hex,'status':'reserved','scope':SCOPE,'authorization':AUTH}
    exclusive(HERE/'ownership.json',claim);assert json.loads((HERE/'ownership.json').read_text(encoding='utf8'))==claim
    OUT.mkdir(exist_ok=False)
    paths=set(json.loads((ROOT/'output/rare-cure-vial/protected-baseline.json').read_text(encoding='utf8')))
    for folder in ('assets','scripts','scenes','tests'):
        for p in (ROOT/folder).rglob('*'):
            if p.is_file() and p.suffix.lower() not in ('.md','.import'):paths.add(p.relative_to(ROOT).as_posix())
    paths.update(('project.godot','AGENTS.md','docs/context/HANDOFF.md','docs/context/JOURNAL.md'))
    baseline={p:sha(ROOT/p) for p in sorted(paths) if (ROOT/p).is_file()};exclusive(OUT/'protected-baseline.json',baseline)
    production={'asset_id':ASSET,'owner':OWNER,'status':'claimed_production_pending','claim':'ferramentas/harvested_fiber_tuft/ownership.json','scope':SCOPE,'authorization':AUTH,'model':'assets/environment_3d/harvested_fiber_tuft/fibras_colhidas.glb','output':'output/harvested-fiber-tuft','protected_baseline':'output/harvested-fiber-tuft/protected-baseline.json','baseline_files':len(baseline),'printed_language':'en_if_any_no_text_planned','human_approval':'pending','godot':'not_run_STOP_preserved','integration':'not_authorized'}
    exclusive(HERE/'production.json',production)
    assert json.loads((HERE/'production.json').read_text(encoding='utf8'))==production and json.loads((HERE/'ownership.json').read_text(encoding='utf8'))==claim
    print('CLAIM VERIFIED',ASSET,OWNER,'reserved; token [REDACTED]; baseline',len(baseline))
if __name__=='__main__':main()
