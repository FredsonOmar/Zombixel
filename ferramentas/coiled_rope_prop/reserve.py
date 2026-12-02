"""Reserve the pending crafted-rope visual prop; do not implement crafting/capture."""
from pathlib import Path
import hashlib,json,uuid
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/coiled-rope-prop'
ASSET='coiled_rope_prop'
OWNER='fuel-market-urban-industrial-follow-on'
SCOPE='Backlog Corda fabricada: ONE original static loosely laid planar spiral of SOLID rope, NOT hollow hose, capture/lead/walker restraint or animated rope. Local scripted Mixar/bpy, no services/credits. One connected closed outward-oriented mesh. Independent artist-coordinate centerline for i=0..240,theta=2*pi*i/96 (2.5 turns),k=.024/(2*pi),radius=.04+k*theta,center=(radius*cos(theta),radius*sin(theta),.00672). Tangent normalized(k*cos(theta)-radius*sin(theta),k*sin(theta)+radius*cos(theta),0);Z=(0,0,1),N=cross(tangent,Z). Cross section12 vertices phi=2*pi*j/12;rho=.006*(1+.12*cos(3*phi-pi/2-12*theta));vertex=center+rho*(cos(phi)*N+sin(phi)*Z). Connect adjacent rings with outward faces,flat triangles,solid planar endcaps (no lumen). Three-lobed traveling shallow geometric twist suggests laid strands,not separate interpenetrating strand meshes. Coilpitch.024m vs maxdiameter.01344 leaves deliberate gaps; do not fill center/gaps. At least i=0,j=9 bottomZ0 authoring datum; expected several support ridges at same datum across turns,not every crosssection atZ0. Analytical matte warm hemp-like material baseColor(.32,.22,.12,1),metallic0,roughness.9; zeroimages. Natural-fiber-like appearance only,not exact plant/species certification. Envelope approximately.20x.20x.01344m ARTISTIC/REVISABLE; derive exact nominal/export bound rather than stretching. No printed text/logos/labels/symbols/ties/wrappers,knots/hook/fastener,person/terrain/building, hollow end,rubber sheen or wire. No procedural map generator, no scan. Validate actual oriented spiral surfaces/topology,solid caps and visible center/interturn clearances,never convex hull entire concave coil. No knot simulation,physical stability/load/lengthcapacity/manufacturing/handling/safety certification. No craftingrecipe change/capturewalker/lootregistration/icon/animation/physics/collision/nav/gameplay/Godot/regression. Previous hose/scrap/architecture and gameplay immutable; preserve STOP,handoff/journal. Human appearance/icon/engine/integration pending.'
AUTH='Standing faça sem parar; sequential original local Mixar/bpy without intermediate approval; human appearance stays pending. No external credits/services or Godot/gameplay authorization.'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def exclusive(p,d):
    with p.open('x',encoding='utf8') as f:json.dump(d,f,indent=2,ensure_ascii=False);f.write('\n')
def main():
    assert Path('C:/Projects/regression-automation/state/STOP').is_file()
    previous=json.loads((ROOT/'output/scrap-metal-pickup/delivery.json').read_text(encoding='utf8'))
    assert previous['state']=='visual_resource_delivered_human_engine_integration_pending' and sha(ROOT/previous['model'])==previous['sha256']
    assert not (ROOT/'assets/environment_3d'/ASSET).exists() and not OUT.exists() and not (HERE/'production.json').exists()
    claim={'asset_id':ASSET,'owner':OWNER,'token':uuid.uuid4().hex,'status':'reserved','scope':SCOPE,'authorization':AUTH}
    exclusive(HERE/'ownership.json',claim);assert json.loads((HERE/'ownership.json').read_text(encoding='utf8'))==claim
    OUT.mkdir(exist_ok=False)
    paths=set(json.loads((ROOT/'output/scrap-metal-pickup/protected-baseline.json').read_text(encoding='utf8')))
    for folder in ('assets','scripts','scenes','tests'):
        for p in (ROOT/folder).rglob('*'):
            if p.is_file() and p.suffix.lower() not in ('.md','.import'):paths.add(p.relative_to(ROOT).as_posix())
    paths.update(('project.godot','AGENTS.md','docs/context/HANDOFF.md','docs/context/JOURNAL.md'))
    baseline={p:sha(ROOT/p) for p in sorted(paths) if (ROOT/p).is_file()};exclusive(OUT/'protected-baseline.json',baseline)
    production={'asset_id':ASSET,'owner':OWNER,'status':'claimed_production_pending','claim':'ferramentas/coiled_rope_prop/ownership.json','scope':SCOPE,'authorization':AUTH,'model':'assets/environment_3d/coiled_rope_prop/corda_enrolada.glb','output':'output/coiled-rope-prop','protected_baseline':'output/coiled-rope-prop/protected-baseline.json','baseline_files':len(baseline),'printed_language':'en_if_any_no_text_planned','human_approval':'pending','godot':'not_run_STOP_preserved','integration':'not_authorized'}
    exclusive(HERE/'production.json',production)
    assert json.loads((HERE/'production.json').read_text(encoding='utf8'))==production and json.loads((HERE/'ownership.json').read_text(encoding='utf8'))==claim
    print('CLAIM VERIFIED',ASSET,OWNER,'reserved; token [REDACTED]; baseline',len(baseline))
if __name__=='__main__':main()
