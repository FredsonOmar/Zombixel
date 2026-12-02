"""145 broad visual relief masses over attenuated144grain, no photo sampling."""
import numpy as np
from PIL import Image


def smoothstep(x):
    x=np.clip(x,0,1);return x*x*(3-2*x)


def layers(shape,c):
    rng=np.random.default_rng(c['macro_seed'])
    def noise(size):
        raw=rng.uniform(0,1,(size,size)).astype('<f4');return np.asarray(Image.fromarray(raw).resize((shape[1],shape[0]),Image.Resampling.BICUBIC),dtype=float)
    first=.85*noise(5)+.15*noise(13);second=.8*noise(4)+.2*noise(11);a=smoothstep((first-c['first_threshold'])/c['first_transition']);b=smoothstep((second-c['second_threshold'])/c['second_transition']);b*=a;macro=c['first_height']*a+c['second_height']*b;return macro,a,b


def compose(original,substrate,c):
    base=4.5+substrate.astype(float);residual=original[:,:,2].astype(float)-base;control=base+c['grain_gain']*residual;macro,a,b=layers(substrate.shape,c);candidate=control+macro;return control.astype('<f4'),candidate.astype('<f4'),macro,a,b
