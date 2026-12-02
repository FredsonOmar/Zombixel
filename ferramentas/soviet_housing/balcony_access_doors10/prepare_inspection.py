"""Fresh inspector reusing all five balcony libraries, altered access-door shell only."""
from pathlib import Path
import hashlib,json,os
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-access-doors10'
TOOLS=ROOT/'ferramentas/soviet_housing/balcony_access_doors10'

def main():
    claim=json.loads((UNIT/'claim.json').read_text());assert claim['owner']=='soviet-housing-conversation-video-exterior'
    target=UNIT/'inspecao';assert not target.exists()
    source=Path(claim['prior_inspection']);model=UNIT/'raw-a/shell_doors.glb';assert model.is_file()
    target.mkdir()
    for name in ('project.godot','balcony_generator.gd','inspection_free.gd','generation_checks.gd','inspection_checks.gd','ui_checks.gd'):
        (target/name).write_bytes((source/name).read_bytes())
    for name in ('open_rail','open_partial','glazed_smooth','glazed_siding','glazed_aged'):
        os.link(source/(name+'.glb'),target/(name+'.glb'))
    os.link(model,target/'secao_simetrica.glb')
    text=(source/'inspection.tscn').read_text(encoding='utf-8');assert text.count('path="res://balcony_generator.gd"')==1
    (target/'inspection.tscn').write_text(text.replace('path="res://balcony_generator.gd"','path="res://access_doors.gd"'),encoding='utf-8')
    for name in ('access_doors.gd','door_checks.gd'):(target/name).write_bytes((TOOLS/name).read_bytes())
    print('ACCESS_DOOR_INSPECTOR_PREPARED',target)

if __name__=='__main__':main()
