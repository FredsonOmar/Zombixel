"""141 read-only analytic contribution map at actual140fine-mesh XY witnesses.
Not a camera-visibility/zbuffer measurement or a photographic coverage estimate.
"""
from pathlib import Path
import hashlib,json,runpy,datetime
import numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment141';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def raw_grain_max(xy,rows):
    maximum=np.zeros(len(xy))
    for row in rows:
        cx,cy=row['center'];rx,ry=row['radii'];extent=max(rx,ry)*1.6;mask=(abs(xy[:,0]-cx)<=extent)&(abs(xy[:,1]-cy)<=extent)
        if not np.any(mask):continue
        x=xy[mask,0]-cx;y=xy[mask,1]-cy;s,co=np.sin(row['angle']),np.cos(row['angle']);u=(x*co+y*s)/rx;v=(-x*s+y*co)/ry;distance=np.full(len(x),-100.)
        for phase,den in zip(row['phases'],row['denominators']):distance=np.maximum(distance,(u*np.cos(phase)+v*np.sin(phase))/den)
        a,b,c,d=row['tilt'];cap=np.maximum(np.minimum(.74+a*u+b*v,.80+c*u+d*v),0);shape=cap*np.clip((1-distance)*5,0,1);maximum[mask]=np.maximum(maximum[mask],row['height']*shape)
    return maximum


def main():
    folder=OUT/'diagnosis';assert not folder.exists();c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    for p,v in c['frozen_inputs'].items():assert sha(p)==v,p
    source=json.loads(Path(c['source140_delivery']).read_text());config=json.loads(Path(c['source140_claim']).read_text());helper=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')));value=runpy.run_path(str(Path(__file__).with_name('build_patch127.py')))['values'];doc,blob=helper['read'](c['source_model']);p=doc['meshes'][0]['primitives'][0];position=value(doc,blob,p['attributes']['POSITION']);xy=np.unique(position[316800*3:,:2],axis=0).astype(float);del blob,position
    surface=runpy.run_path(str(Path(__file__).with_name('surface_local132.py')));base,records=surface['recipe']();remaining=[row for i,row in enumerate(records) if i not in config['removed_coarse_contributors']];groups129=json.loads(Path(config['source129_manifest']).read_text())['compound_cluster_records'];hierarchy=json.loads(Path(c['source140_records']).read_text());children=hierarchy['new140'];assert len(children)==309
    before=surface['evaluate'](xy,base,remaining,groups129);after=surface['evaluate'](xy,base,remaining+children,groups129);ceiling=config['absolute_height_ceiling'];x0,x1,y0,y1=config['position_envelope'];edge=np.minimum.reduce((xy[:,0]-x0,x1-xy[:,0],xy[:,1]-y0,y1-xy[:,1]));fade=np.clip(edge/config['edge_fade_width'],0,1);effect=np.maximum(np.minimum(after,ceiling)-np.minimum(before,ceiling),0)*fade;footprint=raw_grain_max(xy,children)>0;threshold=c['effect_threshold'];labels=np.zeros(len(xy),np.uint8);labels[footprint]=1;labels[effect>=threshold]=2;labels[(fade<1)&footprint]=3;assert np.isfinite(effect).all()
    colors=np.array([[69,104,142],[221,164,61],[64,166,111],[167,118,170]],np.uint8);xlo,xhi=xy[:,0].min(),xy[:,0].max();ylo,yhi=xy[:,1].min(),xy[:,1].max();ix=np.rint((xy[:,0]-xlo)/.000375).astype(int);iy=np.rint((xy[:,1]-ylo)/.000375).astype(int);plan=np.full((iy.max()+1,ix.max()+1,3),245,np.uint8);buckets={}
    for x,y,label in zip(ix,iy,labels):buckets.setdefault((int(x),int(y)),set()).add(int(label))
    ambiguous=0
    for (x,y),values in buckets.items():
        if len(values)>1:plan[-1-y,x]=[100,100,100];ambiguous+=1
        else:plan[-1-y,x]=colors[next(iter(values))]
    counts={str(i):int(np.sum(labels==i)) for i in range(4)};assert sum(counts.values())==len(xy);folder.mkdir();data=folder/'field-map141.npz';np.savez_compressed(data,xy=xy.astype('<f4'),labels=labels,effect=effect.astype('<f4'),fade=fade.astype('<f4'),footprint=footprint)
    image=Image.new('RGB',(1000,730),(244,243,239));draw=ImageDraw.Draw(image);font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',16);draw.text((18,14),'141 - Onde os clastos140 contribuem para a altura?',font=font,fill=(25,30,33));plot=Image.fromarray(plan).resize((600,600),Image.Resampling.NEAREST);image.paste(plot,(18,55));legend=['Sem footprint dos309clastos','Footprint: efeito menor que o limiar','Efeito maior/igual ao limiar','Margem de transição do estudo']
    for i,label in enumerate(legend):
        y=70+i*108;draw.rectangle((640,y,661,y+21),fill=tuple(colors[i]));draw.text((640,y+30),label,font=small,fill=(25,30,33));draw.text((640,y+53),f'{counts[str(i)]} pontos XY',font=small,fill=(45,50,52))
    draw.text((18,669),'Mapa em planta da receita, amostrado nos XY reais da malha; não é aparência nem visibilidade da câmera.',font=small,fill=(35,39,42));draw.text((18,695),f'Limiar artístico {threshold}; não mede cobertura física da referência. Modelos e renders anteriores intactos.',font=small,fill=(35,39,42));board=folder/'mapa-contribuicoes141.png';image.save(board)
    with Image.open(board) as im:im.load();assert im.size==(1000,730)
    report={'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'owner':c['owner'],'source_model':c['source_model'],'source_model_sha256':sha(c['source_model']),'source140_records':c['source140_records'],'source140_records_sha256':sha(c['source140_records']),'generator_sha256':sha(__file__),'unique_actual_fine_XY_witnesses':len(xy),'recipe_children':len(children),'effect_threshold_artistic':threshold,'label_counts':counts,'label_meanings':dict(enumerate(legend)),'effect_min_max':[float(effect.min()),float(effect.max())],'effect_at_or_above_threshold_count':int(np.sum(effect>=threshold)),'footprint_count':int(footprint.sum()),'inner_full_fade_point_count':int(np.sum(fade==1)),'inner_effective_point_count':int(np.sum((fade==1)&(effect>=threshold))),'map_grid_dimensions':[int(plan.shape[1]),int(plan.shape[0])],'multiple_FLOAT_XY_per_plotbin_ambiguous_labels':ambiguous,'map_file':str(data),'map_sha256':sha(data),'board':str(board),'board_sha256':sha(board),'limitations':['XYanalyticheightcontribution,notactualcameraocclusionorparticlevisiblecount.','Thresholdisanartisticdiagnostic,notphysicalcoverageorfidelity.','PlotcollapsesnearlyequalFLOATlatticebins;NPZretainsallXYwitnesses.','Doesnotchangegeometry,materials,camera,gameplay,canonicalassetsorSTOP.'],'asset_produced':False,'building_changed':False,'goal_complete':False}
    with (folder/'diagnosis141.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2,ensure_ascii=False)
    print('DOMINANCE141_DIAGNOSIS',json.dumps({k:report[k] for k in ('unique_actual_fine_XY_witnesses','label_counts','effect_at_or_above_threshold_count','footprint_count','inner_full_fade_point_count','inner_effective_point_count','multiple_FLOAT_XY_per_plotbin_ambiguous_labels')}),flush=True)


if __name__=='__main__':main()
