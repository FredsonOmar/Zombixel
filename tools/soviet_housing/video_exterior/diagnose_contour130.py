"""130 morphology-only crop board of the existing reference and actual129 render.
No new model, source image editing, segmentation, depth inference or rendering.
"""
from pathlib import Path
import hashlib,json,os,textwrap
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment130'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target=Path(os.environ.get('CONTOUR130_OUT',str(OUT/'diagnostic'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned130output required')
    claim=json.loads((OUT/'claim.json').read_text());assert claim['owner']=='soviet-housing-conversation-video-exterior'
    for p,v in claim['frozen_inputs'].items():assert sha(p)==v,p
    rows=claim['regions'];target.mkdir();board=Image.new('RGB',(1200,820),(244,243,239));draw=ImageDraw.Draw(board)
    heading=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',25);font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',20)
    small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',17)
    draw.text((20,16),'130 — diagnóstico local de contorno e faces',font=heading,fill=(28,33,35))
    draw.text((20,53),'Recortes reais. As caixas apenas localizam as regiões observadas.',font=font,fill=(43,48,50))
    records=[]
    for i,row in enumerate(rows):
        left=20+i*600;draw.text((left,94),row['label'],font=font,fill=(28,33,35))
        with Image.open(row['source']) as im:im.load();crop=im.convert('RGB').crop(row['crop'])
        native=target/(row['id']+'-native.png');assert not native.exists();crop.save(native)
        # One isotropic display transform, explicitly not a physical scale match.
        scale=min(550/crop.width,490/crop.height);size=(round(crop.width*scale),round(crop.height*scale))
        view=crop.resize(size,Image.Resampling.LANCZOS);origin=(left+(550-size[0])//2,135+(490-size[1])//2)
        board.paste(view,origin);x0,y0,_,_=row['crop'];box=row['observation_box']
        mapped=[round(origin[0]+(box[0]-x0)*scale),round(origin[1]+(box[1]-y0)*scale),round(origin[0]+(box[2]-x0)*scale),round(origin[1]+(box[3]-y0)*scale)]
        draw.rectangle(mapped,outline=(26,160,185),width=3)
        for j,line in enumerate(textwrap.wrap(row['finding'],width=49)):
            assert draw.textbbox((0,0),line,font=font)[2]<555
            draw.text((left,642+26*j),line,font=font,fill=(28,33,35))
        records.append({**row,'source_sha256':sha(row['source']),'native':str(native),'native_sha256':sha(native),'native_size':list(crop.size),'display_scale':scale,'display_size':list(size),'display_origin':list(origin),'mapped_observation_box':mapped})
    for i,line in enumerate(['Morfologia comparada, não o mesmo fragmento nem escala física: luz e perspectiva diferentes.',
                             'Ampliação não recupera detalhes. Sem segmentação, medição de profundidade ou nova geometria.']):
        assert draw.textbbox((0,0),line,font=small)[2]<1160
        draw.text((20,755+25*i),line,font=small,fill=(43,48,50))
    path=target/'diagnostico-contorno130.jpg';assert not path.exists();board.save(path,quality=95,subsampling=0)
    report={'board':str(path),'board_sha256':sha(path),'board_dimensions':[1200,820],'regions':records,
            'generator_sha256':sha(__file__),'claim_sha256':sha(OUT/'claim.json'),
            'geometry_changed':False,'material_changed':False,'new_model_generated':False,'new_render_generated':False,
            'reference_photo_not_texture':True,'boxes_are_manual_localizers_not_silhouette_segmentation':True,
            'physical_scale_or_camera_match_claimed':False,'appearance_approved':False,'goal_complete':False}
    with (target/'manifest.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2,ensure_ascii=False)
    print('CONTOUR130_DIAGNOSTIC_READY',path,flush=True)


if __name__=='__main__':main()
