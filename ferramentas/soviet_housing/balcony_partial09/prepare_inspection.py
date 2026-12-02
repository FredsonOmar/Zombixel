"""Separate five-variant inspection; all four old libraries/shell reused unchanged."""
from pathlib import Path
import importlib.util
import json
import os
import sys
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-partial09'
PRIOR_TOOLS=ROOT/'ferramentas/soviet_housing/balcony_variants06'


def once(text,before,after):
    assert text.count(before)==1,before
    return text.replace(before,after)


def main():
    claim=json.loads((UNIT/'claim.json').read_text());old=json.loads(Path(claim['prior_assets']).read_text())
    assets=UNIT/'assets';out=UNIT/'inspecao'
    assert not assets.exists() and not out.exists()
    assert (UNIT/'candidate/open_partial.glb').is_file()
    assets.mkdir()
    for name,record in old['files'].items():os.link(record['path'],assets/name)
    os.link(UNIT/'candidate/open_partial.glb',assets/'open_partial.glb')
    spec=importlib.util.spec_from_file_location('partial09_camera',ROOT/'ferramentas/soviet_housing/symmetric_section02/prepare_inspection.py')
    adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter);adapter.UNIT=UNIT
    sys.argv=[str(__file__),'--model',str(assets/'shell.glb'),'--out',str(out)];adapter.main()
    for name in ('open_rail','glazed_smooth','glazed_siding','glazed_aged','open_partial'):os.link(assets/(name+'.glb'),out/(name+'.glb'))
    scene=out/'inspection.tscn';text=scene.read_text(encoding='utf-8');scene.write_text(once(text,'path="res://inspection_free.gd"','path="res://balcony_generator.gd"'),encoding='utf-8')
    p=out/'project.godot';text=p.read_text(encoding='utf-8');p.write_text(once(text,'hermes_symmetric_section02_inspection','hermes_balcony_partial09_inspection'),encoding='utf-8')
    generator=(PRIOR_TOOLS/'balcony_generator_approved08.gd').read_text(encoding='utf-8')
    generator=once(generator,'const VARIANT_IDS := ["open_rail", "glazed_smooth", "glazed_siding", "glazed_aged"]','const VARIANT_IDS := ["open_rail", "glazed_smooth", "glazed_siding", "glazed_aged", "open_partial"]')
    generator=once(generator,'"Envidraçada / bege envelhecido"]','"Envidraçada / bege envelhecido", "Aberta / painel parcial"]')
    (out/'balcony_generator.gd').write_text(generator,encoding='utf-8')
    checks=(PRIOR_TOOLS/'generation_checks.gd').read_text(encoding='utf-8')
    checks=once(checks,'inventory.size() == 4','inventory.size() == 5')
    checks=once(checks,'"all four variants reachable"','"all five variants reachable"')
    checks=once(checks,'for variant in range(4):','for variant in range(5):')
    checks=once(checks,'["open_rail", "glazed_smooth", "glazed_siding", "glazed_aged"][variant]','["open_rail", "glazed_smooth", "glazed_siding", "glazed_aged", "open_partial"][variant]')
    checks=once(checks,'"all_four_reachable":true','"all_five_reachable":true')
    (out/'generation_checks.gd').write_text(checks,encoding='utf-8')
    (out/'ui_checks.gd').write_bytes((PRIOR_TOOLS/'ui_checks.gd').read_bytes())
    p=out/'inspection_checks.gd';text=p.read_text(encoding='utf-8');p.write_text(once(text,'Vector3(6.0, 8.5, 5.1)','Vector3(8.0, 8.5, 5.1)'),encoding='utf-8')
    manifest={'source_asset_manifest':claim['prior_assets'],'files':{name:str(assets/name) for name in [*old['files'],'open_partial.glb']},'preservation':'four prior libraries and accepted-canopy shell reused by hardlinks; new library appended only','appearance_approval':False,'campaign_integration':False}
    with (assets/'manifest.json').open('x',encoding='utf-8') as f:json.dump(manifest,f,indent=2)
    print('PARTIAL09_NATIVE_PREPARED',out)


if __name__=='__main__':main()
