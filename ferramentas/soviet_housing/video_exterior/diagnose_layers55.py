"""Read-only exact atlas recomposition and first-surface attribution of canonical53.
No GLB, producer, camera, lighting, material or historical evidence changes.
"""
import datetime,hashlib,io,json,sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-55';PARENT=OUT.parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    if OUT.exists():raise RuntimeError('Immutable layers55 diagnosis exists')
    prior=json.loads((PARENT/'review-53/final-review-53.json').read_text());owner='soviet-housing-conversation-video-exterior'
    assert json.loads((PARENT/'production-claim.json').read_text())['owner']==owner
    preserved={r['model']:r['model_sha256'] for r in prior['records']};preserved.update(prior['protected_models']);preserved.update({str(ROOT/p):h for p,h in prior['source_hashes'].items()})
    reference=ROOT/'docs/main/references/soviet-buildings/video-exterior-frames/frame-03.png';fitpath=PARENT/'review-16/camera-fit16-constrained.json'
    rendered=Path(next(r['renders'][0]['path'] for r in prior['reference_camera_records'] if r['variant']=='video_envelhecido'))
    for p in (reference,fitpath,rendered,Path('C:/Projects/regression-automation/state/STOP')):preserved[str(p)]=sha(p)
    for p,h in preserved.items():assert sha(p)==h,p
    sys.path[:0]=[str(Path(__file__).parent),str(ROOT/'ferramentas/soviet_housing')]
    from validate import Audit
    from diagnose_stack37 import projection,selftest
    import macro_fields,patch_finish13,head_repair34
    selftest();model=Path(next(r['model'] for r in prior['records'] if r['variant']=='video_envelhecido'));a=Audit(model);audit=a.run();assert not audit['errors']
    assert a.doc['scenes'][a.doc.get('scene',0)]=={'nodes':[0]}
    assert not any(any(k in n for k in ('translation','rotation','scale','matrix')) for n in a.doc['nodes'])
    def raster(index):
        with Image.open(io.BytesIO(bytes(a.view(a.doc['images'][index]['bufferView'])[0]))) as im:im.load();return im.convert('RGB')
    tile=raster(0);actual=raster(4);atlas_crop=(int((6+27)*8192/72),int((16.1-8.75)*2048/16.1),int((8.4+27)*8192/72)+1,int((16.1-8.0)*2048/16.1)+1)
    stages={};stage_hashes={}
    def capture(name,image):
        stage_hashes[name]=hashlib.sha256(image.tobytes()).hexdigest();stages[name]=image.crop(atlas_crop)
    old13=patch_finish13.apply_wall_repairs;old34=head_repair34.apply
    def wrapped13(image,aged):
        capture('01_initial_repair_fields',image);out=old13(image,aged);capture('02_after_patch13',out);return out
    def wrapped34(image,aged):
        out=old34(image,aged);capture('03_after_head34',out);return out
    class CaptureTexture:
        def __init__(self):self.doc={'materials':[{'pbrMetallicRoughness':{}}]};self.identical=None
        def texture(self,name,image):
            self.identical=np.array_equal(np.asarray(image),np.asarray(actual));assert self.identical
            return 0
    source=Path(macro_fields.__file__).read_text();anchor='    base=sample*factor[:,:,None]';assert source.count(anchor)==1
    instrumented=source.replace(anchor,anchor+"\n    capture('00_exposure_before_repairs',Image.fromarray(np.uint8(np.clip(base,0,255))))",1)
    ns={'__file__':macro_fields.__file__,'__name__':'layer55_in_memory_instrumentation','capture':capture}
    patch_finish13.apply_wall_repairs=wrapped13;head_repair34.apply=wrapped34
    try:
        exec(compile(instrumented,macro_fields.__file__,'exec'),ns);sink=CaptureTexture();ns['wall_atlas'](sink,0,tile,True);assert sink.identical
    finally:patch_finish13.apply_wall_repairs=old13;head_repair34.apply=old34
    # Surface attribution uses the exact exported primitive roles and triangle UV1.
    fit=json.loads(fitpath.read_text());alltri=[];alluv=[];roles=[]
    for mesh in a.doc['meshes']:
        for prim in mesh['primitives']:
            pos=np.array(a.accessor(prim['attributes']['POSITION'])[1]);ids=np.array(a.accessor(prim['indices'])[1]).ravel().reshape(-1,3);tri=pos[ids];world=tri[:,:,[0,2,1]].copy();world[:,:,1]*=-1
            # Some distant building parts lie behind this narrow camera.
            # Use homogeneous frustum halfspaces before perspective division;
            # triangles crossing the near plane remain candidates, not deleted.
            basis=np.array([fit['camera_right'],-np.array(fit['camera_up']),fit['camera_forward']])
            camera_points=(world-np.array(fit['camera_xyz']))@basis.T
            xx=camera_points[:,:,0];yy=camera_points[:,:,1];zz=camera_points[:,:,2];focal=fit['focal_pixels']
            halfspaces=(zz-.5,xx*focal+(288-199)*zz,(337-288)*zz-xx*focal,yy*focal+(512-183)*zz,(286-512)*zz-yy*focal)
            keep=np.ones(len(tri),bool)
            for plane in halfspaces:keep&=~np.all(plane<0,axis=1)
            alltri.extend(tri[keep]);roles.extend([a.doc['materials'][prim['material']]['name']]*int(keep.sum()))
            uv=np.array(a.accessor(prim['attributes']['TEXCOORD_1'])[1]) if 'TEXCOORD_1' in prim['attributes'] else None
            alluv.extend(uv[ids][keep] if uv is not None else np.full((int(keep.sum()),3,2),np.nan))
    tris=np.array(alltri);uvs=np.array(alluv);v0=tris[:,0];e1=tris[:,1]-v0;e2=tris[:,2]-v0;camera=np.array(fit['camera_xyz']);org=camera[[0,2,1]]*np.array([1,1,-1]);s=org-v0;q=np.cross(s,e1);q_e2=np.einsum('ij,ij->i',e2,q)
    mapping=np.full((103,138),-1,int);hitxy=np.full((103,138,3),np.nan);uvmap=np.full((103,138,2),np.nan)
    def hit(px,py):
        dw=np.array(fit['camera_forward'])+(px-288)/fit['focal_pixels']*np.array(fit['camera_right'])-(py-512)/fit['focal_pixels']*np.array(fit['camera_up']);d=dw[[0,2,1]]*np.array([1,1,-1]);d/=np.linalg.norm(d)
        hh=np.cross(np.broadcast_to(d,e2.shape),e2);det=np.einsum('ij,ij->i',e1,hh);inv=np.divide(1.,det,out=np.zeros_like(det),where=abs(det)>1e-10);u=inv*np.einsum('ij,ij->i',s,hh);v=inv*(q@d);tt=inv*q_e2
        valid=(abs(det)>1e-10)&(u>=-1e-8)&(v>=-1e-8)&(u+v<=1+1e-8)&(tt>1e-5);ii=np.where(valid)[0]
        if not len(ii):return None
        k=ii[np.argmin(tt[ii])];return k,org+tt[k]*d,(1-u[k]-v[k])*uvs[k,0]+u[k]*uvs[k,1]+v[k]*uvs[k,2]
    for y in range(103):
        for x in range(138):
            result=hit(x+199+.5,y+183+.5)
            if result is not None:mapping[y,x],hitxy[y,x],uvmap[y,x]=result
    palette={'exposed_aggregate_facade':(208,162,65),'primary_window_mineral_returns':(72,179,210),'primary_window_white_frames':(236,236,236),'primary_window_glazing_0':(122,93,176),'primary_window_glazing_1':(166,108,180),'recess_shadow':(46,46,48)}
    segmentation=np.full((103,138,3),230,np.uint8);counts=Counter()
    for k,role in enumerate(roles):
        selected=mapping==k;counts[role]+=int(selected.sum());segmentation[selected]=palette.get(role,(111,111,111))
    counts={k:v for k,v in counts.items() if v};probe=[]
    for px,py in ((240,210),(250,217),(260,222),(275,230),(285,235),(290,240),(270,245),(250,240)):
        r=hit(px,py);k,xyz,uv=r;probe.append({'pixel':[px,py],'first_hit_material':roles[k],'point_gltf':xyz.tolist(),'uv1':uv.tolist()})
    # Verify UV1 on selected facade pixels against independent world mapping.
    facade=np.zeros(mapping.shape,bool)
    for k,role in enumerate(roles):
        if role=='exposed_aggregate_facade':facade|=mapping==k
    expected_uv=np.stack(((hitxy[:,:,0]+27)/72,(16.1-hitxy[:,:,1])/16.1),axis=-1)
    max_uv_error=float(np.max(np.abs(uvmap[facade]-expected_uv[facade])));assert max_uv_error<2e-7
    arrays=[np.asarray(stages[name]).astype(np.int16) for name in stages];delta_summary=[]
    for i in range(1,len(arrays)):
        d=arrays[i]-arrays[i-1];delta_summary.append({'from':list(stages)[i-1],'to':list(stages)[i],'changed_crop_pixels':int(np.any(d!=0,axis=2).sum()),'maximum_channel_change':int(np.abs(d).max())})
    for p,h in preserved.items():assert sha(p)==h,p
    OUT.mkdir();font=ImageFont.truetype('arial.ttf',18);small=ImageFont.truetype('arial.ttf',17)
    def board(name,panels,labels,lines):
        width=sum(im.width for im in panels)+12*(len(panels)+1);measure=ImageDraw.Draw(Image.new('RGB',(1,1)));wrapped=[]
        for text in lines:
            line=''
            for word in text.split():
                trial=(line+' '+word).strip()
                if line and measure.textbbox((0,0),trial,font=small)[2]>width-24:wrapped.append(line);line=word
                else:line=trial
            if line:wrapped.append(line)
        height=max(im.height for im in panels)+44+20+25*len(wrapped);im=Image.new('RGB',(width,height),'#ece9e2');draw=ImageDraw.Draw(im);x=12
        for label,panel in zip(labels,panels):draw.text((x,9),label,font=font,fill='#161616');im.paste(panel,(x,44));x+=panel.width+12
        y=44+max(p.height for p in panels)+12
        for line in wrapped:draw.text((12,y),line,font=small,fill='#161616');y+=25
        dest=OUT/name;im.save(dest,quality=95)
        with Image.open(dest) as check:check.load();assert check.size==im.size
        return {'path':str(dest),'sha256':sha(dest),'dimensions':list(im.size)}
    with Image.open(reference) as im:im.load();ref=im.convert('RGB').crop((199,183,337,286)).resize((552,412),Image.Resampling.LANCZOS)
    with Image.open(rendered) as im:im.load();render=im.convert('RGB').crop((199,183,337,286)).resize((552,412),Image.Resampling.LANCZOS)
    board1=board('diagnostico-superficies55.jpg',[ref,render,Image.fromarray(segmentation).resize((552,412),Image.Resampling.NEAREST)],['Vídeo: região inspecionada','Modelo53: render existente','Primeira superfície do GLB'],['Ouro: fachada com atlas; ciano: retornos do vão; branco: perfis; roxo: vidro. Cores são rótulos técnicos, não materiais.', 'Primeiro encontro geométrico por pixel; transparência/refração dos vidros não simuladas. Nenhum modelo alterado.'])
    panels=[stages[name].resize((480,260),Image.Resampling.NEAREST) for name in stages]
    board2=board('diagnostico-camadas55.jpg',panels,['0: exposição antes reparos','1: campos iniciais','2: após reparos13','3: após reparo34 = atual53'],['Mesmo recorte do atlas em coordenadas autoraisX6..8,4/Y8..8,75; sem luz de render, não é fotografia ou comparação de realismo.', 'Reexecução instrumentada em memória usa o tile exportado0. Atlas final inteiro idêntico ao image4do GLB53, sem gravar textura completa.'])
    report={'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'read-only attribution diagnosis; not a new model or visual acceptance','canonical_revision':53,'model':str(model),'model_sha256':sha(model),'scripts':{str(Path(__file__)):sha(__file__)},'preserved_hashes':preserved,'source_instrumentation':'Exactly one in-memory capture insertion after base=sample*factor; wrappers capture inputs/outputs of actual13/34calls. Producers on disk unchanged.','exact_full_atlas_recomposed':sink.identical,'full_stage_pixel_sha256':stage_hashes,'atlas_crop_pixels':atlas_crop,'stage_crop_deltas':delta_summary,'candidate_triangle_count_for_rays':len(tris),'pixel_grid':[138,103],'first_hit_pixel_counts':counts,'uv1_world_mapping_max_abs_error':max_uv_error,'probes':probe,'boards':[board1,board2],'limits':['Producer-stage recomposition validates tracing of this existing recipe, not independence or fidelity.','First geometric hit only; BLEND/refraction/renderer normals/light not simulated. Window/museum identity not inferred.','Atlas crops have deliberately different framing from reference-pixel crops; never compare their shapes as a camera match.','No GLB/producer/material/camera/light/catalog/runtime/interior changes; STOPretained. Goal incomplete.']}
    with (OUT/'layers-diagnosis55.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2,ensure_ascii=False)
    print('LAYERS55_OK',len(preserved),'hashes',len(tris),'candidate triangles',json.dumps(counts),json.dumps(delta_summary),flush=True)
if __name__=='__main__':main()
