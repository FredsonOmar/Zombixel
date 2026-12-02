"""Isolate diffuse-grain contrast from normal strength and grain scale."""
import numpy as np
from PIL import Image
FACTOR=.60

def apply(image):
    data=np.asarray(image.convert('RGB'),dtype=np.float64)
    mean=data.mean(axis=(0,1),keepdims=True)
    return Image.fromarray(np.uint8(np.clip(np.rint(mean+(data-mean)*FACTOR),0,255)))
