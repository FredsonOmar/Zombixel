"""Private16 inspector: reuse old models and append two window libraries."""
from pathlib import Path
import hashlib,json,os
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-window-types16'
TOOLS=ROOT/'ferramentas/soviet_housing/balcony_window_types16'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    c=json.loads((UNIT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    assert (UNIT/'corrected-resource-GREEN.log').is_file() and 'WINDOW16_RESOURCE_GREEN' in (UNIT/'corrected-resource-GREEN.log').read_text()
    target=UNIT/'inspecao';assert not target.exists();target.mkdir();source=Path(c['source_viewer'])
    for p in source.iterdir():
        if p.is_file() and p.suffix in ['.gd','.godot','.tscn']:(target/p.name).write_bytes(p.read_bytes())
    for name,record in c['old_models'].items():
        assert sha(record['path'])==record['sha256'];os.link(record['path'],target/(name+'.glb'))
    for name in ['glazed_slide4','glazed_outward2']:os.link(UNIT/'corrected-a'/(name+'.glb'),target/(name+'.glb'))
    for name in ['opening_windows.gd','native_windows.gd','native_clip.gd']:(target/name).write_bytes((TOOLS/name).read_bytes())
    p=target/'inspection.tscn';text=p.read_text();assert text.count('path="res://access_doors.gd"')==1;p.write_text(text.replace('path="res://access_doors.gd"','path="res://opening_windows.gd"'),encoding='utf-8')
    p=target/'balcony_generator.gd';text=p.read_text();a='const VARIANT_IDS := ["open_rail", "glazed_smooth", "glazed_siding", "glazed_aged", "open_partial"]';b=a[:-1]+', "glazed_slide4", "glazed_outward2"]';assert text.count(a)==1;text=text.replace(a,b)
    a='const VARIANT_LABELS := ["Aberta / guarda-corpo", "Envidraçada / painel liso", "Envidraçada / frisos", "Envidraçada / bege envelhecido", "Aberta / painel parcial"]';b=a[:-1]+', "Correr / 4 folhas", "Abrir para fora / 2 folhas"]';assert text.count(a)==1;p.write_text(text.replace(a,b),encoding='utf-8')
    p=target/'project.godot';text=p.read_text();old='hermes_coherent_painted_wood15_inspection';assert text.count(old)==1;p.write_text(text.replace(old,'hermes_balcony_window_types16_inspection'),encoding='utf-8')
    for name in ['inspection_free.gd','access_doors.gd']:assert sha(target/name)==sha(source/name)
    print('WINDOW16_INSPECTOR_PREPARED',target)
if __name__=='__main__':main()
