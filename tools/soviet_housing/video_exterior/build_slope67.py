"""Fresh isolated slope trial within review65; never writes canonical models."""
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/soviet-housing-video-exterior/review-65/slope-correction67'
sys.path.insert(0,str(Path(__file__).parent))


def main():
    target=Path(os.environ.get('SLOPE67_OUT',str(OUT/'candidate'))).resolve()
    if not target.is_relative_to(OUT.resolve()) or target.exists() or target==OUT.resolve():
        raise RuntimeError('Fresh slope67 directory required')
    claim=json.loads((OUT/'claim.json').read_text())
    if claim['owner']!='soviet-housing-conversation-video-exterior':
        raise RuntimeError('Slope67 owner changed')
    import canopy_slope67
    import canopy65
    import build_review65
    previous=canopy65.attach
    try:
        canopy65.attach=canopy_slope67.attach
        os.environ['HOUSING65_OUT']=str(target)
        build_review65.main()
    finally:
        canopy65.attach=previous
    print('SLOPE67_STAGING_ONLY',target,flush=True)


if __name__=='__main__':main()
