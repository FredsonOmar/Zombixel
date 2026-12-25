"""Inspect actual A/B renders, make paired zoom sheets and GIFs."""
import argparse
import json
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFont

def build(folder, outside_tolerance=0, prefix="isometric-atlas", global_change=False):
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
        outside_counts=[]
        outside_max=[]
        for r in seq:
            images=[Image.open(folder/r[v]).convert("RGB") for v in ("before","after")]
            assert all(im.size==(1280,720) for im in images)
            x,y=(round(r["center"][k]*images[0].size[k]/r["viewport"][k]) for k in range(2))
            box=(x-80,y-80,x+80,y+80)
            diff=ImageChops.difference(*images)
            bounds=diff.getbbox()
            assert bounds is not None,(direction,r["frame"],"identical pixels")
            red,green,blue=diff.split()
            outside=ImageChops.lighter(ImageChops.lighter(red,green),blue)
            outside.paste(0,box)
            outside_counts.append(sum(outside.histogram()[1:]))
            outside_max.append(outside.getextrema()[1])
            assert global_change or outside_max[-1]<=outside_tolerance,(direction,r["frame"],bounds,box,outside_max[-1])
            red,green,blue=diff.crop(box).split()
            mask=ImageChops.lighter(ImageChops.lighter(red,green),blue)
            counts.append(mask.width*mask.height-mask.histogram()[0])
            assert counts[-1]>0,(direction,r["frame"],"no actor-region differences")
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
        crops[0].save(folder/f"{prefix}-{direction}-ab.gif",save_all=True,append_images=crops[1:],duration=durations,loop=0,disposal=2)
        stats[direction]={"pairs":len(seq),"min_changed_pixels":min(counts),"max_changed_pixels":max(counts),"outside_changed_pixels_max":max(outside_counts),"outside_channel_delta_max":max(outside_max),"outside_tolerance":None if global_change else outside_tolerance,"global_change":global_change,"ticks":ticks}
    zoom.save(folder/f"{prefix}-ab-zoom.png")
    wide.save(folder/f"{prefix}-ab-game.png")
    (folder/"pixel-audit.json").write_text(json.dumps(stats,indent=2))
    print(json.dumps(stats))

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--outside-tolerance", type=int, choices=(0,1), default=0)
    parser.add_argument("--prefix", default="isometric-atlas")
    parser.add_argument("--global-change", action="store_true", help="Allow full-scene visual changes; still report outside-region differences")
    args=parser.parse_args()
    build(args.folder,args.outside_tolerance,args.prefix,args.global_change)
