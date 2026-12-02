"""Read-only first-surface map of canonical58 entrance and canopy/door gap.
Camera16 retained. No GLB, producer, lighting, material or geometry edits.
"""
import datetime,hashlib,json,sys
from pathlib import Path
from collections import Counter
import numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3];PARENT=ROOT/'output/soviet-housing-video-exterior';OUT=PARENT/'review-59'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
BOX=(245,545,430,670)
def to_gltf(v):return np.asarray(v)[...,[0,2,1]]*np.array([1,1,-1])
def to_world(v):return np.asarray(v)[...,[0,2,1]]*np.array([1,-1,1])
def main():
    assert not OUT.exists(),'Immutable diagnosis59 exists'
    prior=json.loads((PARENT/'review-58/final-review-58.json').read_text());owner='soviet-housing-conversation-video-exterior'
    assert json.loads((PARENT/'production-claim.json').read_text())['owner']==owner
    reference=ROOT/'docs/main/references/soviet-buildings/video-exterior-frames/frame-03.png';fitpath=PARENT/'review-16/camera-fit16-constrained.json';stop=Path('C:/Projects/regression-automation/state/STOP');assert stop.exists()
    fitted=next(r for r in prior['reference_camera_records'] if r['variant']=='video_envelhecido');rendered=Path(fitted['renders'][0]['path']);model=Path(next(r['model'] for r in prior['records'] if r['variant']=='video_envelhecido'))
    preserved={r['model']:r['model_sha256'] for r in prior['records']};preserved.update(prior['protected_models']);preserved.update({str(ROOT/p):h for p,h in prior['source_hashes'].items()})
    for p in (reference,fitpath,rendered,stop,Path(__file__)):preserved[str(p)]=sha(p)
    for p,h in preserved.items():assert sha(p)==h,p
    sys.path[:0]=[str(Path(__file__).parent),str(ROOT/'ferramentas/soviet_housing')]
    from validate import Audit
    from diagnose_stack37 import projection,selftest
    selftest();a=Audit(model);audit=a.run();assert not audit['errors'];assert a.doc['scenes'][a.doc.get('scene',0)]=={'nodes':[0]}
    assert not any(any(k in n for k in ('translation','rotation','scale','matrix')) for n in a.doc['nodes'])
    fit=json.loads(fitpath.read_text());basis=np.array([fit['camera_right'],-np.array(fit['camera_up']),fit['camera_forward']]);camera=np.array(fit['camera_xyz']);origin=to_gltf(camera);alltri=[];allroles=[];keepall=[]
    x0,y0,x1,y1=BOX
    for mesh in a.doc['meshes']:
        for p in mesh['primitives']:
            pos=np.asarray(a.accessor(p['attributes']['POSITION'])[1]);ids=np.asarray(a.accessor(p['indices'])[1]).ravel().reshape(-1,3);tri=pos[ids];role=a.doc['materials'][p['material']]['name'];alltri.extend(tri);allroles.extend([role]*len(tri))
            q=(to_world(tri)-camera)@basis.T;xx,yy,zz=q[:,:,0],q[:,:,1],q[:,:,2];f=fit['focal_pixels'];cx,cy=fit['principal_point']
            planes=(zz-.5,xx*f+(cx-x0)*zz,(x1-cx)*zz-xx*f,yy*f+(cy-y0)*zz,(y1-cy)*zz-yy*f);keep=np.ones(len(tri),bool)
            for plane in planes:keep&=~np.all(plane<0,axis=1)
            keepall.extend(keep.tolist())
    alltri=np.array(alltri);allroles=np.array(allroles);keepall=np.array(keepall);tri=alltri[keepall];roles=allroles[keepall]
    def make_hit(tri):
        v0=tri[:,0];e1=tri[:,1]-v0;e2=tri[:,2]-v0;s=origin-v0;q=np.cross(s,e1);qe=np.einsum('ij,ij->i',q,e2)
        def hit(px,py):
            dw=np.array(fit['camera_forward'])+(px-cx)/f*np.array(fit['camera_right'])-(py-cy)/f*np.array(fit['camera_up']);direction=to_gltf(dw);direction/=np.linalg.norm(direction)
            hh=np.cross(np.broadcast_to(direction,e2.shape),e2);det=np.einsum('ij,ij->i',e1,hh);inv=np.divide(1.,det,out=np.zeros_like(det),where=abs(det)>1e-10);u=inv*np.einsum('ij,ij->i',s,hh);v=inv*(q@direction);tt=inv*qe;valid=(abs(det)>1e-10)&(u>=-1e-8)&(v>=-1e-8)&(u+v<=1+1e-8)&(tt>1e-5);ii=np.where(valid)[0]
            if not len(ii):return None
            k=int(ii[np.argmin(tt[ii])]);return k,origin+tt[k]*direction
        return hit
    hit=make_hit(tri);fullhit=make_hit(alltri)
    palette={'canopy_underside':(229,179,54),'low_wing_underside':(242,216,140),'primary_entrance_brown_leaf':(174,87,48),'blue_green_entrance_metal':(56,171,184),'exposed_aggregate_facade':(158,148,122),'door_lintel':(194,90,187),'primary_fixture_muted_unlit51':(245,237,194),'weathered_roof_metal':(83,96,118),'recess_shadow':(34,34,38)}
    def label(role,point,k):
        normal=np.cross(tri[k,1]-tri[k,0],tri[k,2]-tri[k,0]);normal/=np.linalg.norm(normal)
        x,y,z=point
        if role=='exposed_concrete' and normal[1]<-.9:
            if 6.599<x<9.091 and 4.049<z<6.061 and 3.019<y<3.291:return 'canopy_underside'
            if 5.909<x<6.631 and 4.049<z<5.951 and 3.019<y<3.131:return 'low_wing_underside'
        if role=='galvanized_steel' and 6.724<x<8.276 and 2.929<y<3.011 and 4.189<z<4.291:return 'door_lintel'
        return role
    mapping=Image.new('RGB',(x1-x0,y1-y0),(232,232,232));pixels=mapping.load();counts=Counter();samples={}
    for y in range(y0,y1):
        for x in range(x0,x1):
            r=hit(x+.5,y+.5)
            if r is None:counts['miss']+=1;continue
            k,point=r;tag=label(roles[k],point,k);counts[tag]+=1;pixels[x-x0,y-y0]=palette.get(tag,(110,110,110));samples.setdefault(tag,(x+.5,y+.5))
    probes=[]
    # Full-geometry controls independently omit the frustum candidate pruning.
    for tag in ('canopy_underside','primary_entrance_brown_leaf','blue_green_entrance_metal','door_lintel','exposed_aggregate_facade','primary_fixture_muted_unlit51','weathered_roof_metal','recess_shadow'):
        if tag not in samples:continue
        px,py=samples[tag];filtered=hit(px,py);full=fullhit(px,py);assert full is not None;assert roles[filtered[0]]==allroles[full[0]];assert np.max(abs(filtered[1]-full[1]))<1e-6
        reprojection=projection(to_world(filtered[1])[None,:],fit)[0];assert np.max(abs(reprojection-[px,py]))<1e-6
        probes.append({'tag':tag,'pixel':[px,py],'material':str(roles[filtered[0]]),'point_gltf':filtered[1].tolist(),'full_geometry_agrees':True,'reprojection_max_error':float(np.max(abs(reprojection-[px,py])))})
    leaf=alltri[allroles=='primary_entrance_brown_leaf'];assert len(leaf)==28
    leaf_lo=leaf.reshape(-1,3).min(0);leaf_hi=leaf.reshape(-1,3).max(0);leaf_top=leaf_hi[1]
    # Actual roof underside50: b(z)=3.02+.27*(z-4.05)/2.01.
    top_vertices=np.unique(leaf.reshape(-1,3)[np.abs(leaf.reshape(-1,3)[:,1]-leaf_top)<1e-6],axis=0);gaps=[]
    for xyz in top_vertices:
        if 6.6<=xyz[0]<=9.09 and 4.05<=xyz[2]<=6.06:
            roof_y=3.02+.27*(xyz[2]-4.05)/2.01;gaps.append({'leaf_top_point_gltf':xyz.tolist(),'roof_underside_y':float(roof_y),'vertical_gap_authoral_units':float(roof_y-xyz[1])})
    assert gaps and all(g['vertical_gap_authoral_units']>0 for g in gaps)
    for p,h in preserved.items():assert sha(p)==h,p
    OUT.mkdir();(OUT/'production-claim.json').write_text(json.dumps({'owner':owner,'scope':'readonlyentrancefirstsurfacesofcanonical58 and canopy/leafgap; noGLB59orproductionchange','continuous_refinement_authorized':True,'aesthetic_approval':False},indent=2))
    font=ImageFont.truetype('arial.ttf',18);small=ImageFont.truetype('arial.ttf',16)
    with Image.open(reference) as im:im.load();ref=im.convert('RGB').crop(BOX).resize((555,375),Image.Resampling.LANCZOS)
    with Image.open(rendered) as im:im.load();now=im.convert('RGB').crop(BOX).resize((555,375),Image.Resampling.LANCZOS)
    legend=['Ouro: inferior da marquise; laranja: folha da porta; ciano: painéis; magenta: travessa da porta.', 'Mapa: primeiro encontro geométrico, não sombra/cor simulada ou identificação da superfície real do vídeo.', 'Mesma câmera16 aproximada. A folha do modelo sobe quase até a cobertura; a referência mostra separação maior.', 'Sem baixar a porta, clarear materiais ou alterar iluminação nesta etapa; cotas abaixo são apenas do modelo.']
    board=Image.new('RGB',(1713,545),'#ece9e2');draw=ImageDraw.Draw(board)
    for i,(im,title) in enumerate(zip((ref,now,mapping.resize((555,375),Image.Resampling.NEAREST)),('Vídeo: topo da entrada','58: render existente','58: primeiras superfícies do GLB'))):draw.text((12+i*567,8),title,font=font,fill='#161616');board.paste(im,(12+i*567,40))
    for i,line in enumerate(legend):draw.text((12,432+i*25),line,font=small,fill='#161616')
    boardpath=OUT/'diagnostico-superficies-entrada59.jpg';board.save(boardpath,quality=95)
    with Image.open(boardpath) as im:im.load();assert im.size==board.size
    report={'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'read-only diagnosis59; noGLB59 or aestheticapproval','model':str(model),'model_sha256':sha(model),'camera':str(fitpath),'camera_sha256':sha(fitpath),'reference':str(reference),'render':str(rendered),'render_sha256':sha(rendered),'preserved_hashes':preserved,'crop_pixels':list(BOX),'full_triangle_count':len(alltri),'candidate_triangle_count':len(tri),'first_hit_pixel_counts':dict(counts),'full_geometry_controls':probes,'leaf_triangles':len(leaf),'leaf_bounds_gltf':[leaf_lo.tolist(),leaf_hi.tolist()],'canopy_to_leaf_top_gaps':gaps,'board':{'path':str(boardpath),'sha256':sha(boardpath),'dimensions':list(board.size)},'limits':['First geometric hit ignores alpha/refraction, light/shadow and exposure. Doesnotestablishphysicalcauseofbrightphotoarea.','Points/normalclassificationfromexportedmodel, notphotosurfacerecovery. Nativecamera16parityalreadyverified58, notindependentlenscalibration.','Gapcoordinatesareauthoralnotrealmeasurements. No referencegapnumericallyfitted or lowerdoortrialapplied.','Any laterdoorheightproposalrequiresleaf/frame/aperture/backingfit and fulloldcornerpreservation outsideapprovedenvelope; notjustshrinkingbrownpaint.','No gameplay/Godot/runtime/interiors/catalog/integration/material/producerchanges. CentralSTOPretained. Overallgoal incomplete.']}
    with (OUT/'entry-diagnosis59.json').open('x',encoding='utf-8') as fp:json.dump(report,fp,indent=2,ensure_ascii=False)
    print('ENTRY59_OK',len(preserved),'hashes',len(tri),'candidate_triangles',len(alltri),'full_triangles',len(probes),'full_controls');print(json.dumps(dict(counts)));print('LEAF_Y_TOP',float(leaf_top),'GAP_RANGE',min(g['vertical_gap_authoral_units'] for g in gaps),max(g['vertical_gap_authoral_units'] for g in gaps))
if __name__=='__main__':main()
