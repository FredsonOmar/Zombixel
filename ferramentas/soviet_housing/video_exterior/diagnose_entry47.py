"""Read-only geometry-projection diagnosis of the primary entrance.

No camera fitting, generation, canonical/producer writes or hidden-face claims.
Contours are projected model surfaces, not edge detections from the photograph.
"""
import datetime,hashlib,json,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/soviet-housing-video-exterior/review-47'
PARENT=OUT.parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
sys.path.insert(0,str(Path(__file__).parent))
from diagnose_stack37 import projection,selftest
sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
from validate import Audit

def hull(points):
    ps=sorted(set(tuple(map(float,p)) for p in points))
    def turn(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    lo=[];hi=[]
    for p in ps:
        while len(lo)>1 and turn(lo[-2],lo[-1],p)<=0:lo.pop()
        lo.append(p)
    for p in reversed(ps):
        while len(hi)>1 and turn(hi[-2],hi[-1],p)<=0:hi.pop()
        hi.append(p)
    return lo[:-1]+hi[:-1]

def main():
    if OUT.exists():raise RuntimeError('Immutable entry diagnosis47 already exists')
    current=json.loads((PARENT/'review-45/final-review-45.json').read_text())
    assert json.loads((PARENT/'production-claim.json').read_text())['owner']=='soviet-housing-conversation-video-exterior'
    preserved={r['model']:r['model_sha256'] for r in current['records']}
    preserved.update(current['protected_models']);preserved.update({str(ROOT/p):v for p,v in current['source_hashes'].items()})
    for p,v in preserved.items():assert sha(p)==v,p
    stop=Path('C:/Projects/regression-automation/state/STOP');assert stop.exists();preserved[str(stop)]=sha(stop)
    fitted=next(r for r in current['reference_camera_records'] if r['variant']=='video_envelhecido')
    assert fitted['projection']['analytic_native_max_abs_error_pixels']<.002
    render=Path(fitted['renders'][0]['path']);assert sha(render)==fitted['renders'][0]['sha256']
    fitpath=PARENT/'review-16/camera-fit16-constrained.json';fit=json.loads(fitpath.read_text())
    assert sha(fitpath)==json.loads((PARENT/'review-45/final/manifest-reference45.json').read_text())['camera_fit_sha256']
    selftest()
    model=Path(next(r['model'] for r in current['records'] if r['variant']=='video_envelhecido'))
    a=Audit(model);audit=a.run();assert not audit['errors']
    comp=a.doc['nodes'][0]['extras']['components']
    alltri=[]
    for mesh in a.doc['meshes']:
        for primitive in mesh['primitives']:
            role=a.doc['materials'][primitive['material']]['name']
            ps=np.array(a.accessor(primitive['attributes']['POSITION'])[1]);ids=np.array(a.accessor(primitive['indices'])[1]).ravel()
            alltri.extend((role,ps[ids[i:i+3]]) for i in range(0,len(ids),3))
    selected=[]
    for c in comp:
        if c['name'] in ('primary_canopy_front_fascia','primary_canopy_wing_fascia') or c['name']=='canopy_panel_front' and 5<c['center'][0]<10:
            selected.append(c)
    assert len(selected)==4
    contours=[]
    for c in selected:
        center=np.array(c['center']);half=np.array(c['size'])/2
        tris=[t for role,t in alltri if role==c['material'] and np.all(t>=center-half-1e-5) and np.all(t<=center+half+1e-5)]
        if c['name']=='canopy_panel_front':
            # The adjacent return ends at the exact rear plane and contributes
            # two narrow cap triangles inside this box. Reject only those caps;
            # the actual front-panel cap spans its complete chamfered width.
            back=center[2]-half[2]
            tris=[t for t in tris if not (np.all(np.abs(t[:,2]-back)<1e-5) and np.ptp(t[:,0])<c['size'][0]-.006-1e-5)]
        assert len(tris)==28,(c['name'],len(tris))
        pts=np.concatenate(tris);world=pts[:,[0,2,1]].copy();world[:,1]*=-1
        pixels=projection(world,fit);poly=hull(pixels)
        contours.append({'name':c['name'],'center':c['center'],'material':c['material'],'triangle_count':len(tris),'actual_bounds_gltf':[pts.min(0).tolist(),pts.max(0).tolist()],'projected_hull':poly,'projected_bbox':[pixels.min(0).tolist(),pixels.max(0).tolist()]})
    reference=ROOT/'docs/main/references/soviet-buildings/video-exterior-frames/frame-03.png'
    with Image.open(reference) as im:im.load();ref=im.convert('RGB')
    with Image.open(render) as im:im.load();now=im.convert('RGB')
    assert ref.size==now.size==(576,1024)
    overlay=ref.copy();actual=now.copy();colors=['#ffbd2e','#ff5d73','#25d7ef','#6dff72']
    for image in (overlay,actual):
        draw=ImageDraw.Draw(image)
        for c,color in zip(contours,colors):draw.line(c['projected_hull']+[c['projected_hull'][0]],fill=color,width=2)
    crop=(165,510,485,810);panels=[im.crop(crop).resize((480,450),Image.Resampling.LANCZOS) for im in (ref,overlay,actual)]
    font=ImageFont.truetype('arial.ttf',19);small=ImageFont.truetype('arial.ttf',17)
    board=Image.new('RGB',(1488,605),'#ece9e2');draw=ImageDraw.Draw(board)
    labels=('Vídeo: entrada','Vídeo + contornos do modelo45','Render45 + mesmos contornos')
    for j,(im,label) in enumerate(zip(panels,labels)):
        x=12+j*492;draw.text((x,10),label,font=font,fill='#161616');board.paste(im,(x,44))
    lines=['Contornos de 4 peças reais exportadas, não quinas detectadas no vídeo. Mesma câmera16, sem novo ajuste.',
           'Sobreposição serve para localizar divergências; não é calibração, medida física ou proposta já modelada.',
           'Painéis até o piso parcialmente ocultos pelo texto/vegetação. Não usar as bases ocultas para ajustar altura.']
    for j,line in enumerate(lines):draw.text((12,510+j*27),line,font=small,fill='#161616')
    for p,v in preserved.items():assert sha(p)==v,p
    OUT.mkdir()
    dest=OUT/'diagnostico-entrada-projecao47.jpg';board.save(dest,quality=95)
    with Image.open(dest) as im:im.load();dimensions=list(im.size)
    report={'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'observer_correction':'Initial bounding-box selection included 2 narrow adjacent-return cap triangles at the front-panel rear plane. Their exported X spans .054 versus .474 for panel cap; corrected selection excludes only these contact caps, not model geometry. Initial no-output failure preserved in session tool result.','scope':'read-only current45 entrance projection; no newGLB/camera fit or material changes','canonical_revision':45,'model':str(model),'model_sha256':sha(model),'camera':str(fitpath),'camera_sha256':sha(fitpath),'reference':str(reference),'reference_sha256':sha(reference),'render45':str(render),'render45_sha256':sha(render),'script_sha256':sha(__file__),'native_parity_reused_from_exact45_receipt':fitted['projection']['analytic_native_max_abs_error_pixels'],'synthetic_projection_controls':'diagnose_stack37.selftest executed: translation recovery/behindcamera rejection','contours':contours,'board':{'path':str(dest),'sha256':sha(dest),'dimensions':dimensions},'preserved_hashes':preserved,'aesthetic_user_approval':False,'limits':['Projected hull from exact active45 triangle coordinates; own scene parser uses identity assembly nodes as in currentGLB.','No reference edge correspondence solved; no scalar error or dimension fitting claimed.','Reference can contain perspective/occlusion/crop/lens effects not recovered.','Baseline/camera retained, not independent optical calibration.','No renderer process or engine runtime initiated; existing hash-bound45render reused.','Entry bottom occluded by subtitles/vegetation, not a valid direct height measurement.','No gameplay/interiors/integration/catalog changes, central STOP retained.']}
    with (OUT/'entry-projection47.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2,ensure_ascii=False)
    print('ENTRY_DIAGNOSIS47_OK',len(contours),'components',sum(c['triangle_count'] for c in contours),'triangles',len(preserved),'preserved_hashes')
    print(json.dumps([{'name':c['name'],'center':c['center'],'projected_bbox':c['projected_bbox']} for c in contours],indent=2))

if __name__=='__main__':main()
