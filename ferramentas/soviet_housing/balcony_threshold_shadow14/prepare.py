"""Prepare a private14 viewer; no model rebuild, no historical writes."""
from pathlib import Path
import json,hashlib,os
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-threshold-shadow14'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    claim=json.loads((UNIT/'claim.json').read_text());assert claim['owner']=='soviet-housing-conversation-video-exterior'
    source=Path(claim['source_viewer']);out=UNIT/'inspecao';assert not out.exists()
    for p,h in claim['protected'].items():assert sha(p)==h,p
    out.mkdir()
    files={}
    for p in source.iterdir():
        if not p.is_file() or p.suffix=='.log':continue
        target=out/p.name
        if p.suffix in ['.glb','.png']:os.link(p,target)
        else:target.write_bytes(p.read_bytes())
        files[p.name]=sha(p)
    (UNIT/'viewer-baseline.json').write_text(json.dumps({'source':str(source),'files':files},indent=2),encoding='utf-8')
    print('THRESHOLD14_PREPARED',out)
if __name__=='__main__':main()
