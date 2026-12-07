"""Inspect actual A/B renders, make paired zoom sheets and GIFs."""
import argparse
import json
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFont

def build(folder):
    m=json.loads((folder/"manifest.json").read_text(encoding="utf-8"))
    font=ImageFont.truetype("arial.ttf",20)
    zoom=Image.new("RGB",(1920,1984),"#202824")
    wide=Image.new("RGB",(1280,1560),"#202824")
    zd,wd=ImageDraw.Draw(zoom),ImageDraw.Draw(wide)
    stats={}
    for i,direction in enumerate(("east","west","north","south")):
        seq=[r for r in m["records"] if r["direction"]==direction]
        assert [r["frame"] for r in seq]==list(range(8))
        crops=[]
        counts=[]
        for r in seq:
            images=[Image.open(folder/r[v]).convert("RGB") for v in ("before","after")]
            assert all(im.size==(1280,720) for im in images)
            x,y=(round(r["center"][k]*images[0].size[k]/r["viewport"][k]) for k in range(2))
            box=(x-80,y-80,x+80,y+80)
            diff=ImageChops.difference(*images)
            bounds=diff.getbbox()
            assert bounds is not None,(direction,r["frame"],"identical pixels")
            assert box[0]<=bounds[0]<=bounds[2]<=box[2] and box[1]<=bounds[1]<=bounds[3]<=box[3],(direction,r["frame"],bounds,box)
            red,green,blue=diff.crop(box).split()
            mask=ImageChops.lighter(ImageChops.lighter(red,green),blue)
            counts.append(mask.width*mask.height-mask.histogram()[0])
            pair=Image.new("RGB",(640,350),"#202824")
            pd=ImageDraw.Draw(pair)
            for j,(label,img) in enumerate(zip(("BEFORE","AFTER"),images)):
                crop=img.crop(box)
                x0=r["frame"]*240
                y0=i*496+j*248
                zoom.paste(crop.resize((240,240),Image.Resampling.NEAREST),(x0,y0+8))
                zd.text((x0+5,y0+8),f"{direction.upper()} {label} {r['frame']}",font=font,fill="white",stroke_width=2,stroke_fill="black")
                pair.paste(crop.resize((320,320),Image.Resampling.NEAREST),(j*320,30))
                pd.text((j*320+8,3),f"{label} / {direction} / {r['frame']}",font=font,fill="white")
                if r["frame"]==0:
                    wide.paste(img.resize((640,360),Image.Resampling.LANCZOS),(j*640,i*390+30))
                    wd.text((j*640+10,i*390+5),f"{direction.upper()} / {label}",font=font,fill="white")
            crops.append(pair)
        ticks=[r["tick"] for r in seq]
        durations=[max(20,round((b-a)*1000/60)) for a,b in zip(ticks,ticks[1:])]+[max(20,round((ticks[-1]-ticks[-2])*1000/60))]
        crops[0].save(folder/f"isometric-atlas-{direction}-ab.gif",save_all=True,append_images=crops[1:],duration=durations,loop=0,disposal=2)
        stats[direction]={"pairs":len(seq),"min_changed_pixels":min(counts),"max_changed_pixels":max(counts),"ticks":ticks}
    zoom.save(folder/"isometric-atlas-ab-zoom.png")
    wide.save(folder/"isometric-atlas-ab-game.png")
    (folder/"pixel-audit.json").write_text(json.dumps(stats,indent=2))
    print(json.dumps(stats))

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    build(parser.parse_args().folder)
