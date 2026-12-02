"""Frozen-coordinate observer for the serrated threshold, not art approval."""
from pathlib import Path
import argparse,json
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-threshold-shadow14'
ROI=(350,872,590,878)
def metric(path):
    with Image.open(path) as image:
        image.load();assert image.size==(1000,1000)
        a=np.asarray(image.convert('RGB'),dtype=float)
    x0,y0,x1,y1=ROI
    return float(a[y0:y1,x0:x1].mean(2).std(axis=1).mean())
def main():
    p=argparse.ArgumentParser();p.add_argument('image',type=Path);p.add_argument('--baseline',action='store_true');args=p.parse_args()
    score=metric(args.image)
    print(json.dumps({'threshold_row_luminance_std':score,'limit':5.0,'ROI':ROI,'baseline':args.baseline}))
    assert score<=5.0,'Repeated sawtooth contrast on threshold exceeds fixed5RGB8'
if __name__=='__main__':main()
