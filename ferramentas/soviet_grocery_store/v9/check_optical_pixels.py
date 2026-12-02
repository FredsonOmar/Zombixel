"""Pixel evidence of actual transmission, not only a material property flag."""
from pathlib import Path
import hashlib,json
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-grocery-store/v9-glass'
ON=BASE/'review/qa-transmission-on.png';OFF=BASE/'review/qa-transmission-off.png'
# Central target region, declared from the fixed diagnostic camera.
CROP=(500,200,700,700)
def decode(p):
 with Image.open(p) as im:im.load();return np.array(im.convert('RGB').crop(CROP),dtype=np.int16)
if __name__=='__main__':
 dest=BASE/'optical-pixel-check.json'
 if dest.exists():raise FileExistsError(dest)
 on,off=decode(ON),decode(OFF);delta=np.abs(on-off)
 red=(on[:,:,0]>on[:,:,2]+80)&(on[:,:,0]>on[:,:,1]+80)
 blue=(on[:,:,2]>on[:,:,0]+80)&(on[:,:,2]>on[:,:,1]+80)
 off_saturated=((off.max(2)-off.min(2))>80).sum()
 checks={'target_red_through_glass':int(red.sum())>1000,'target_blue_through_glass':int(blue.sum())>1000,'opaque_control_hides_target':int(off_saturated)<100,'actual_image_difference':float(delta.mean())>20}
 out={'passed':all(checks.values()),'checks':checks,'crop':CROP,'red_pixels':int(red.sum()),'blue_pixels':int(blue.sum()),'opaque_saturated_pixels':int(off_saturated),'mean_absolute_RGB_difference':float(delta.mean()),'on_sha256':hashlib.sha256(ON.read_bytes()).hexdigest(),'off_sha256':hashlib.sha256(OFF.read_bytes()).hexdigest(),'limits':'Synthetic target existed only in temporary browser QA, never in the delivered GLB. Display RGB evidence, not a calibrated physical transmittance measurement.'}
 dest.write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8');print(json.dumps(out))
 if not out['passed']:raise SystemExit(1)
