"""151 sampling diagnostic: original render and actual projected triangle edges."""
from pathlib import Path
import hashlib,json
import numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment151/diagnosis/sampling-probe';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    c=json.loads((OUT/'claim.json').read_text());report=json.loads((OUT/'native-projection.json').read_text());cap=json.loads(Path(c['capture']).read_text());assert sha(cap['render'])==cap['render_sha256'];assert sha(OUT/'projected-grid.npz')==report['projected_grid_sha256']
    with Image.open(cap['render']) as im:im.load();original=im.convert('RGB')
    crop=(340,300,440,400);overlay=original.crop(crop).resize((400,400),Image.Resampling.NEAREST);draw=ImageDraw.Draw(overlay)
    with np.load(OUT/'projected-grid.npz',allow_pickle=False) as f:p=f['pixels'].copy()
    segments=[]
    for start,end in [(p[:,:-1],p[:,1:]),(p[:-1,:],p[1:,:]),(p[:-1,:-1],p[1:,1:])]:
        for a,b in zip(start.reshape(-1,2),end.reshape(-1,2)):
            if max(a[0],b[0])<crop[0] or min(a[0],b[0])>crop[2] or max(a[1],b[1])<crop[1] or min(a[1],b[1])>crop[3]:continue
            scaled=[((float(p[0])-crop[0])*4,(float(p[1])-crop[1])*4) for p in (a,b)]
            draw.line(scaled,fill=(25,190,235),width=1);segments.append([a.tolist(),b.tolist()])
    assert segments;canvas=Image.new('RGB',(1240,650),(244,243,239));d=ImageDraw.Draw(canvas);font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18);bold=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',23)
    titles=['151: render preservado','Região 100×100, ampliada 4×','Mesma região + malha projetada']
    panels=[ImageOps.contain(original,(390,400),Image.Resampling.LANCZOS),original.crop(crop).resize((400,400),Image.Resampling.NEAREST),overlay]
    for i,(title,panel) in enumerate(zip(titles,panels)):
        x=12+412*i;assert d.textbbox((0,0),title,font=bold)[2]<410;d.text((x,18),title,font=bold,fill=(20,26,34));canvas.paste(panel,(x+(400-panel.width)//2,72));
    # Mark the inspected region in the full-image panel, using its actual scale.
    pw,ph=panels[0].size;ox=12+(400-pw)//2;oy=72;d.rectangle((ox+crop[0]*pw/800,oy+crop[1]*ph/800,ox+crop[2]*pw/800,oy+crop[3]*ph/800),outline=(25,190,235),width=2)
    lines=[f"Grade real: 321×321. Célula mediana: {report['cell_horizontal_pixel_lengths_quantiles'][2]:.2f} px × {report['cell_vertical_pixel_lengths_quantiles'][2]:.2f} px.",f"Diâmetro curto nominal mediano: {report['nominal_short_diameter_pixels_quantiles'][2]:.2f} px / {report['nominal_short_diameter_cells_quantiles'][2]:.2f} células.",'Linhas azuis: arestas projetadas da geometria reimportada; não são textura nova nem novo render.', 'Extremos nominais não são silhuetas visíveis. A medição não prova que resolução seja a causa única.', 'Modelo, materiais e iluminação não foram alterados; a referência principal continua sendo o close 134.']
    for i,line in enumerate(lines):assert d.textbbox((0,0),line,font=font)[2]<1210;d.text((15,500+27*i),line,font=font,fill=(37,43,52))
    target=OUT/'diagnostico-amostragem151.png';assert not target.exists();canvas.save(target)
    receipt={'path':str(target),'sha256':sha(target),'size':list(canvas.size),'original_render':cap['render'],'original_render_sha256':cap['render_sha256'],'native_projection_sha256':sha(OUT/'native-projection.json'),'crop':list(crop),'crop_scale':4,'crop_resampling':'nearest-neighbor diagnostic; no recovered detail','overlaid_actual_triangle_segments_intersecting_crop':len(segments),'projection_does_not_test_depth_occlusion':True,'no_geometry_or_lighting_change':True,'generator_sha256':sha(__file__)}
    with (OUT/'board.json').open('x',encoding='utf-8') as f:json.dump(receipt,f,indent=2)
    print('SAMPLING151_DIAGNOSTIC_BOARD_OK',json.dumps(receipt))


if __name__=='__main__':
    from PIL import ImageOps
    main()
