"""Fresh wood13 viewer reusing current12 geometry controls and five libraries."""
from pathlib import Path
import json,os
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-painted-wood13'
def main():
    claim=json.loads((UNIT/'claim.json').read_text());assert claim['owner']=='soviet-housing-conversation-video-exterior';source=Path(claim['prior_inspection']);out=UNIT/'inspecao';assert not out.exists();out.mkdir()
    for name in ['project.godot','inspection.tscn','inspection_free.gd','access_doors.gd','balcony_generator.gd','photo_detail.gd','native_checks.gd','generation_checks.gd','ui_checks.gd','animation_checks.gd','diagnose.gd']:(out/name).write_bytes((source/name).read_bytes())
    for name in ['open_rail','open_partial','glazed_smooth','glazed_siding','glazed_aged']:os.link(source/(name+'.glb'),out/(name+'.glb'))
    os.link(UNIT/'candidate/shell_painted_wood.glb',out/'secao_simetrica.glb')
    print('WOOD13_VIEWER_PREPARED',out)
if __name__=='__main__':main()
