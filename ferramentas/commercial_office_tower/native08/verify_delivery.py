"""Independent native08 receipt, immutable-source and decoded-pixel checks."""
from pathlib import Path
import hashlib,io,json,struct,sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/commercial-office-tower/revision-08'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify(target):
    folder=(OUT/target).resolve();folder.relative_to(OUT)
    report=json.loads((folder/'native-report.json').read_text());assert report['failures']==0 and report['count']==len(report['checks']) and report['count']>555
    assert all(c['passed'] for c in report['checks']) and report['mesh_instances']==254 and report['renderer']=='forward_plus'
    assert len(report['captures'])==41
    for c in report['captures']:
        p=Path(c['path']);assert sha(p)==c['sha256']
        with Image.open(p) as im:im.load();assert im.size==(1280,900)
    comparisons=[]
    for v in ['overview','glass','corner','roof']:
        arrays={n:np.array(Image.open(folder/('coat-'+v+'-'+n+'.png')).convert('RGB'))[250:850,20:1260] for n in ['original','wrong','correct','correct-repeat','restored','color-wrong','color-correct']}
        pairs={}
        for a,b in [('original','restored'),('wrong','correct'),('correct','correct-repeat'),('color-wrong','color-correct')]:
            delta=np.abs(arrays[a].astype(int)-arrays[b].astype(int));pairs[a+'__'+b]={'max':int(delta.max()),'mean':float(delta.mean()),'changed_pixels':int(np.any(delta,axis=2).sum())}
            if (a,b)!=('wrong','correct'):assert np.array_equal(arrays[a],arrays[b]),(v,a,b,pairs[a+'__'+b])
        assert pairs['wrong__correct']['changed_pixels']>0,(v,'no material effect')
        comparisons.append({'view':v,'crop':[20,250,1260,850],'pairs':pairs})
    raw=(OUT/'godot-inspection/model.glb').read_bytes();n=struct.unpack_from('<I',raw,12)[0];gltf=json.loads(raw[20:20+n]);binary=raw[28+n:]
    def image(index):
        i=gltf['textures'][index]['source'];view=gltf['bufferViews'][gltf['images'][i]['bufferView']];b=view.get('byteOffset',0)
        im=Image.open(io.BytesIO(binary[b:b+view['byteLength']]));im.load();return np.asarray(im.convert('RGBA'))
    mats={m['name']:m for m in gltf['materials']};maps=[]
    for r in json.loads((folder/'native-map-readback.json').read_text()):
        mat=mats[r['material']];indices={'albedo':mat['pbrMetallicRoughness']['baseColorTexture']['index'],'normal':mat['normalTexture']['index'],'roughness':mat['pbrMetallicRoughness']['metallicRoughnessTexture']['index']}
        for role,i in indices.items():
            read=r['maps'][role];p=Path(read['path']);assert sha(p)==read['sha256'];native=np.asarray(Image.open(p).convert('RGBA'));original=image(i);assert np.array_equal(original,native),(r['material'],role,'native decoded image differs')
            maps.append({'material':r['material'],'role':role,'dimensions':[native.shape[1],native.shape[0]],'decoded_pixels_equal_GLTF':True})
    assert len(maps)==27
    protected=json.loads((OUT/'contract.json').read_text())['protected'];assert all(sha(Path(p))==h for p,h in protected.items())
    return {'passed':True,'native_checks':report['count'],'native_failures':0,'capture_count':len(report['captures']),'independent_pixel_comparisons':comparisons,'native_map_readbacks':maps,'protected_preserved':True,'geometry_bindings_restored':True,'model_sha256':hashlib.sha256(raw).hexdigest(),'limitation':'Native shader consumer corrects only channel routing. Original importer warnings remain historical/expected; shader rendering differs from StandardMaterial on some pixels. No texture redesign, campaign test or human visual approval.'}
def board(folder):
    cols=2;w=850;rowheight=435;out=Image.new('RGB',(cols*w,4*rowheight),(238,240,242));draw=ImageDraw.Draw(out)
    try:font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',20)
    except OSError:font=ImageFont.load_default()
    names={'overview':'Edifício — visão geral','glass':'Pilares e frisos — detalhe','corner':'Canto envidraçado','roof':'Cobertura'}
    for row,v in enumerate(names):
        for col,(mode,label) in enumerate([('original','Importação original'),('correct','Canais UV corrigidos')]):
            # Keep actual rendered object, omit the changing control panel only.
            top = 215 if v == 'overview' else 245
            im=Image.open(folder/('coat-'+v+'-'+mode+'.png')).convert('RGB').crop((0,top,1280,900));im.thumbnail((840,390))
            x=col*w+(w-im.width)//2;y=row*rowheight+37;out.paste(im,(x,y));draw.text((col*w+15,row*rowheight+8),names[v]+' | '+label,font=font,fill=(15,25,35))
    p=OUT/'Comparacao revestimento UV no Godot.png';out.save(p);return p
if __name__=='__main__':
    target=sys.argv[1];result=verify(target);p=OUT/target/'independent-verification.json'
    with p.open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2)
    print(json.dumps({'passed':True,'report':str(p),'board':str(board(OUT/target)),'native_checks':result['native_checks'],'captures':result['capture_count']}))
