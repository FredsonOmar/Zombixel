"""Fresh, isolated repair12 viewer using frozen source11 controls and libraries."""
from pathlib import Path
import json,os
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-door-repair12'
TOOLS=ROOT/'ferramentas/soviet_housing/balcony_door_repair12'
def main():
    claim=json.loads((UNIT/'claim.json').read_text());assert claim['owner']=='soviet-housing-conversation-video-exterior'
    source=Path(claim['prior_inspection']);out=UNIT/'inspecao-validada';assert not out.exists();assert (UNIT/'validated/shell_repaired.glb').is_file();out.mkdir()
    for name in ['project.godot','inspection.tscn','inspection_free.gd','balcony_generator.gd','access_doors.gd','native_checks.gd','photo_detail.gd','generation_checks.gd','animation_checks.gd','ui_checks.gd','inspection_checks.gd']:(out/name).write_bytes((source/name).read_bytes())
    for name in ['open_rail','open_partial','glazed_smooth','glazed_siding','glazed_aged']:os.link(source/(name+'.glb'),out/(name+'.glb'))
    os.link(UNIT/'validated/shell_repaired.glb',out/'secao_simetrica.glb')
    for name in ['access_doors.gd','animation_checks.gd']:
        path=out/name;text=path.read_text(encoding='utf-8');assert 'BalconyDoorPhoto11_' in text
        path.write_text(text.replace('BalconyDoorPhoto11_','BalconyDoorRepair12_'),encoding='utf-8')
    (out/'diagnose.gd').write_bytes((TOOLS/'diagnose.gd').read_bytes())
    print('DOOR_REPAIR12_VIEWER_PREPARED',out)
if __name__=='__main__':main()
