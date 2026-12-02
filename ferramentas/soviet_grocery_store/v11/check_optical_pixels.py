"""Actual optical positive/negative control for every new window and entry."""
from pathlib import Path
import hashlib,json
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-grocery-store/v11-all-glass'
CROP=(500,200,700,700)
def decode(path):
 with Image.open(path) as im:im.load();return np.array(im.convert('RGB').crop(CROP),dtype=np.int16)
if __name__=='__main__':
 dest=BASE/'optical-pixel-checks.json'
 if dest.exists():raise FileExistsError(dest)
 checks=[]
 for name in ('front-1','front-2','front-3','side','entry'):
  stem='qa-transmission' if name=='entry' else 'qa-'+name
  onpath=BASE/'review'/(stem+'-on.png');offpath=BASE/'review'/(stem+'-off.png');on=decode(onpath);off=decode(offpath)
  red=(on[:,:,0]>on[:,:,2]+80)&(on[:,:,0]>on[:,:,1]+80);blue=(on[:,:,2]>on[:,:,0]+80)&(on[:,:,2]>on[:,:,1]+80);saturated=((off.max(2)-off.min(2))>80).sum();difference=float(np.abs(on-off).mean())
  passed=bool(red.sum()>1000 and blue.sum()>1000 and saturated<100 and difference>20)
  checks.append({'id':name,'passed':passed,'red_pixels':int(red.sum()),'blue_pixels':int(blue.sum()),'opaque_saturated_pixels':int(saturated),'RGB_mean_difference':difference,'on_sha256':hashlib.sha256(onpath.read_bytes()).hexdigest(),'off_sha256':hashlib.sha256(offpath.read_bytes()).hexdigest()})
 result={'passed':all(r['passed'] for r in checks),'controls':checks,'crop':CROP,'limits':'Five temporary targets cover three front sheets, side sheet and shared entrance material. No targets are part of the GLB; display RGB evidence is not physical calibration.'}
 dest.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(result))
 if not result['passed']:raise SystemExit(1)
