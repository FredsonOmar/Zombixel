"""Fresh15 inspector retaining exact14 camera/shadow correction and controls."""
from pathlib import Path
import hashlib,json,os
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/coherent-painted-wood15'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    claim=json.loads((UNIT/'claim.json').read_text());assert claim['owner']=='soviet-housing-conversation-video-exterior'
    source=Path(claim['source_viewer']);target=UNIT/'inspecao';assert not target.exists();target.mkdir()
    for p in source.iterdir():
        if p.is_file() and p.suffix in ['.gd','.tscn','.godot']:(target/p.name).write_bytes(p.read_bytes())
    for name in claim['sources']:os.link(UNIT/'candidate'/(name+'.glb'),target/(name+'.glb'))
    assert sha(target/'inspection_free.gd')==sha(source/'inspection_free.gd')
    print('COHERENT15_INSPECTION_READY',target)
if __name__=='__main__':main()
