"""Download the generated survivor and create a clearly derivative infected variant.
Keeps source ids/attribution alongside the local original scenery.
"""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import urllib.request
from PIL import Image

ROOT = Path(__file__).resolve().parents[1] / 'assets' / 'urban'
ID = '5f0a2305-b2c1-4d6e-8945-b09c5d3fb4d5'
BASE = 'https://backblaze.pixellab.ai/file/pixellab-characters/de27d21f-141c-4cf9-be0f-80b141ea585b/' + ID + '/rotations/'
DIRECTIONS = ['south','south-east','east','north-east','north','north-west','west','south-west']

def fetch(name):
    path = ROOT / ('survivor_' + name + '.png')
    req = urllib.request.Request(BASE + name + '.png?t=1792635359', headers={'User-Agent':'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=60) as response:
        path.write_bytes(response.read())
    im = Image.open(path).convert('RGBA')
    assert im.size == (56,56), im.size
    infected = im.copy()
    for y in range(56):
        for x in range(56):
            red,green,blue,a = im.getpixel((x,y))
            if not a: continue
            value = (red+green+blue)//3
            # Olive/grey decay rather than the survivor's orange and blue.
            if red > green*1.13 and red > blue*1.2:
                col = (int(value*.82), int(value*.9), int(value*.66), a)
            else:
                col = (int(value*.75), int(value*.84), int(value*.72), a)
            infected.putpixel((x,y),col)
    infected.save(ROOT / ('infected_' + name + '.png'))
    return name

with ThreadPoolExecutor(max_workers=4) as pool:
    print('Downloaded and validated:', list(pool.map(fetch,DIRECTIONS)))
