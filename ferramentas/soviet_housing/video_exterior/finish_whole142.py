"""142 shared whole-sample fine finish, procedural134field without its local fade.
Both cases receive exactly this finish. It is not the old140image byte-preserved.
"""
from pathlib import Path
import io,runpy
import numpy as np
from PIL import Image


def create(original122_bytes,bounds):
    helpers=runpy.run_path(str(Path(__file__).with_name('surface_grain134.py')));raw,records=helpers['heightfield']();field=np.tile(raw,(2,2));n=field.shape[0];x0,x1,y0,y1=bounds;xx,yy=np.meshgrid(x0+(np.arange(n)+.5)/n*(x1-x0),y0+(np.arange(n)+.5)/n*(y1-y0));old=helpers['original_vectors'](original122_bytes,xx,yy);slopes=old[:,:,:2]/np.maximum(old[:,:,2,None],1e-4);slopes[:,:,0]-=np.gradient(field,axis=1)/((x1-x0)/n);slopes[:,:,1]+=np.gradient(field,axis=0)/((y1-y0)/n);vectors=np.dstack((slopes,np.ones_like(field)));vectors/=np.linalg.norm(vectors,axis=2)[:,:,None];pixels=np.round((vectors+1)*127.5).clip(0,255).astype(np.uint8);out=io.BytesIO();Image.fromarray(pixels).save(out,format='PNG');return out.getvalue(),field.astype('<f4'),{'dimensions':[n,n],'raw134_512_field_repetitions':[2,2],'raw134_recipe_records':len(records),'local134_edge_fade_used':False,'original122_composed':True,'polarity':'PNGrowsincreaseglTFV;G+=dH/drowasverified122/134route','no_photo_pixels':True,'both_cases_share_same_normal':True,'not_claimed_seamless_PBR_material':True}
