"""Create isolated revision11 viewer; preserve earlier viewers and source libraries."""
from pathlib import Path
import json,os
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-photo-door11'
OLD=ROOT/'ferramentas/soviet_housing/balcony_access_doors10'

def main():
    claim=json.loads((UNIT/'claim.json').read_text());source=Path(claim['prior_inspection']);out=UNIT/'inspecao-finalizada';assert not out.exists();out.mkdir()
    for name in ['project.godot','inspection.tscn','inspection_free.gd','balcony_generator.gd','generation_checks.gd','ui_checks.gd','inspection_checks.gd']:(out/name).write_bytes((source/name).read_bytes())
    for name in ['open_rail','open_partial','glazed_smooth','glazed_siding','glazed_aged']:os.link(source/(name+'.glb'),out/(name+'.glb'))
    os.link(UNIT/'finish-a/shell_photo_door.glb',out/'secao_simetrica.glb')
    text=(OLD/'access_doors.gd').read_text(encoding='utf-8');assert text.count('door_progress * PI * 0.5')==1;(out/'access_doors.gd').write_text(text.replace('door_progress * PI * 0.5','-door_progress * PI * 0.5').replace('BalconyDoor_%d_%s','BalconyDoorPhoto11_%d_%s'),encoding='utf-8')
    text=(OLD/'door_checks.gd').read_text(encoding='utf-8');assert text.count('hinge.rotation.y-PI*0.5')==2
    (out/'door_checks.gd').write_text(text.replace('hinge.rotation.y-PI*0.5','hinge.rotation.y+PI*0.5'),encoding='utf-8')
    text=(OLD/'animation_checks.gd').read_text(encoding='utf-8');assert text.count('hinge.rotation.y-time*PI*0.5')==1
    (out/'animation_checks.gd').write_text(text.replace('hinge.rotation.y-time*PI*0.5','hinge.rotation.y+time*PI*0.5').replace('BalconyDoor_%d_%s','BalconyDoorPhoto11_%d_%s'),encoding='utf-8')
    (out/'photo_detail.gd').write_bytes(Path(__file__).with_name('photo_detail.gd').read_bytes())
    (out/'native_checks.gd').write_bytes(Path(__file__).with_name('native_checks.gd').read_bytes())
    print('PHOTO_DOOR11_VIEWER_PREPARED',out)
if __name__=='__main__':main()
