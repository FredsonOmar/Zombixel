"""Fixed-camera projection diagnosis. No model, builder or camera mutation.

Manual visible corner picks are author annotations, NOT calibrated ground truth.
Translation trials are projected hypotheses, not exported geometry proposals:
wall apertures/back/slabs/supports would need coherent reconstruction together.
"""
from pathlib import Path
import hashlib,json,math,sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/soviet-housing-video-exterior/review-37'
SHA=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
PICKS=np.array([[467.,452.],[469.,510.],[450.,140.]])
LABELS=['low front-left panel top','low front-left panel bottom','blue front-left panel top']
# Bounds are diagnosis limits in arbitrary model units, not construction values.
LOW=np.array([-2.5,-.4,0.]);HIGH=np.array([0.,.8,1.6])

def projection(world,fit,delta=None):
    points=np.asarray(world,float)+(np.zeros(3) if delta is None else delta)
    matrix=np.array([fit['camera_right'],-np.array(fit['camera_up']),fit['camera_forward']])
    q=(points-np.array(fit['camera_xyz']))@matrix.T
    if np.any(q[:,2]<=.5):raise ValueError('Projection behind/too near camera')
    return q[:,:2]/q[:,2,None]*fit['focal_pixels']+np.array(fit['principal_point'])

def fit_translation(world,targets,fit,axes):
    best=None
    for seed in (np.zeros(3),np.array([-.8,.2,.8]),np.array([-1.5,.6,1.2])):
        p=np.zeros(3);p[list(axes)]=seed[list(axes)];p=np.clip(p,LOW,HIGH);lam=.001
        for _ in range(100):
            residual=(projection(world,fit,p)-targets).ravel();jac=[]
            for j in axes:
                q=p.copy();q[j]+=1e-5
                jac.append(((projection(world,fit,q)-targets).ravel()-residual)/1e-5)
            J=np.stack(jac,axis=1);normal=J.T@J
            step=np.linalg.solve(normal+lam*np.diag(np.maximum(np.diag(normal),1e-8)),-J.T@residual)
            q=p.copy();q[list(axes)]+=step;q=np.clip(q,LOW,HIGH)
            candidate=(projection(world,fit,q)-targets).ravel()
            if candidate@candidate<residual@residual:p=q;lam=max(lam*.4,1e-10)
            else:lam=min(lam*5,1e12)
            if np.linalg.norm(step)<1e-8:break
        pixels=projection(world,fit,p);errors=pixels-targets;rmse=float(np.sqrt(np.mean(np.sum(errors**2,axis=1))))
        record={'delta_blender_xyz':p.tolist(),'pixels':pixels.tolist(),'residual_xy':errors.tolist(),'rmse_pixels':rmse,'axes':list(axes)}
        if best is None or rmse<best['rmse_pixels']:best=record
    return best

def exported_corners(path):
    sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
    from validate import Audit
    a=Audit(Path(path));result=a.run()
    if result['errors']:raise ValueError(result['errors'])
    def positions(role):
        values=[]
        for mesh in a.doc['meshes']:
            for prim in mesh['primitives']:
                if a.doc['materials'][prim['material']]['name']==role:values.extend(a.accessor(prim['attributes']['POSITION'])[1])
        return np.asarray(values,float)
    low=positions('primary_low_balcony_brown_pale_paint');blue=positions('reference_balcony_blue_lower')
    # Fall back only to a discovered unambiguous role name; never arbitrary mesh.
    if not len(blue):
        roles=[m['name'] for m in a.doc['materials'] if 'blue' in m['name'] and 'balcony' in m['name']]
        if len(roles)!=1:raise ValueError(('Ambiguous blue role',roles))
        blue=positions(roles[0])
    # Front panel broad face/side skins have 0.08 thickness. Its nominal centre
    # plane is recovered from actual min/max Z, never material-extras coordinates.
    ll=low.min(axis=0);lh=low.max(axis=0);bl=blue.min(axis=0);bh=blue.max(axis=0)
    zlow=lh[2]-.04;zblue=bh[2]-.04
    world=np.array([[ll[0],-zlow,lh[1]],[ll[0],-zlow,ll[1]],[bl[0],-zblue,bh[1]]])
    return world,{'low_bounds_gltf':[ll.tolist(),lh.tolist()],'blue_bounds_gltf':[bl.tolist(),bh.tolist()],'triangles':a.stats['triangles']}

def selftest():
    fit={'camera_right':[1,0,0],'camera_up':[0,0,1],'camera_forward':[0,1,0],'camera_xyz':[0,-10,0],'focal_pixels':700,'principal_point':[288,512]}
    world=np.array([[1,0,2],[1,0,1],[1,0,6]],float);expected=np.array([-.7,0,.8])
    targets=projection(world,fit,expected);sol=fit_translation(world,targets,fit,(0,2))
    assert sol['rmse_pixels']<1e-5 and np.max(np.abs(np.array(sol['delta_blender_xyz'])-expected))<1e-5
    assert np.linalg.norm(projection(world,fit)-targets)>1
    try:projection(np.array([[0,-11,0]]),fit)
    except ValueError:pass
    else:raise AssertionError('Behind camera accepted')
    print('STACK37_SELFTEST_OK synthetic_translation_recovered negative_depth_rejected')

def run():
    if OUT.exists():raise RuntimeError('Immutable diagnosis37 exists')
    prior=json.loads((OUT.parent/'review-36/final-review-36.json').read_text())
    owner='soviet-housing-conversation-video-exterior'
    if json.loads((OUT.parent/'production-claim.json').read_text())['owner']!=owner:raise RuntimeError('Foreign owner')
    originals={r['model']:r['model_sha256'] for r in prior['records']}
    originals.update(prior['protected_models']);originals.update({str(ROOT/p):h for p,h in prior['source_hashes'].items()})
    for p,h in originals.items():assert SHA(p)==h,p
    assert Path('C:/Projects/regression-automation/state/STOP').exists()
    fitpath=OUT.parent/'review-16/camera-fit16-constrained.json';fit=json.loads(fitpath.read_text())
    model=next(r['model'] for r in prior['records'] if r['variant']=='video_envelhecido')
    world,bounds=exported_corners(model);base=projection(world,fit)
    cases={name:fit_translation(world,PICKS,fit,axes) for name,axes in [('horizontal_height',(0,2)),('depth_height',(1,2)),('combined_translation',(0,1,2))]}
    rng=np.random.default_rng(370011);sensitivity=[]
    for _ in range(80):
        targets=PICKS+rng.uniform(-3,3,PICKS.shape)
        sensitivity.append(fit_translation(world,targets,fit,(0,1,2))['delta_blender_xyz'])
    span=np.array(sensitivity)
    reference=ROOT/'docs/main/references/soviet-buildings/video-exterior-frames/frame-03.png'
    current=OUT.parent/'review-36/final-corrected/video_envelhecido_reference_fit.png'
    OUT.mkdir();inputs={'model':{'path':model,'sha256':SHA(model)},'camera':{'path':str(fitpath),'sha256':SHA(fitpath)},'reference':{'path':str(reference),'sha256':SHA(reference)},'render36':{'path':str(current),'sha256':SHA(current)},'script':{'path':str(Path(__file__)),'sha256':SHA(__file__)}}
    report={'scope':'DIAGNOSIS ONLY: same fixed36GLB/camera/light, projected translation hypotheses only; canonical36 remains active.','owner':owner,'aesthetic_approval':False,'manual_corner_order':LABELS,'manual_pixels':PICKS.tolist(),'manual_pick_uncertainty_pixels':3,'world_blender_xyz':world.tolist(),'exported_bounds':bounds,'baseline_pixels':base.tolist(),'baseline_residual_xy':(base-PICKS).tolist(),'baseline_rmse_pixels':float(np.sqrt(np.mean(np.sum((base-PICKS)**2,axis=1)))),'cases':cases,'sensitivity_uniform_perturbations80':{'seed':370011,'not_statistical_confidence_interval':True,'delta_min':span.min(axis=0).tolist(),'delta_max':span.max(axis=0).tolist()},'bounds_art_units':[LOW.tolist(),HIGH.tolist()],'inputs':inputs,'preserved_hashes':originals,'limits':['Only3manuallypickedvisiblecorners across2levels; foliage, thickness and pickdefinition are uncertain.','Fit error on chosen points is not independent validation, camera calibration or physical3D measurement.','Translation/depth/height remain coupled. Commontranslation does not resizepanel or fix stackperiod/interiors.','No translation is approved or exported. Coherent future edit must move wallapertures/backframes/slabs/supports together, not float a balcony.','AllcurrentGLBs/builder/materials/camera/references preserved. No Godot/runtime/catalog or gameplay changes. CentralSTOP retained.','Fullsubjectframe2500/2800/3000continuity previouslyinspected; other shot after3200 excluded.']}
    (OUT/'projection-diagnosis37.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
    font=ImageFont.truetype('arial.ttf',17);small=ImageFont.truetype('arial.ttf',16)
    tiles=[]
    for title,path,pixels,color in [('Referência: pontos manuais',reference,PICKS,'#ffdc3c'),('36: projeção atual',current,base,'#ff6476'),('Hipótese: translação limitada',reference,np.array(cases['combined_translation']['pixels']),'#00e5ff')]:
        im=Image.open(path).convert('RGB');draw=ImageDraw.Draw(im)
        for i,((x,y),(tx,ty)) in enumerate(zip(pixels,PICKS)):
            draw.line((x,y,tx,ty),fill=color,width=3);draw.ellipse((x-5,y-5,x+5,y+5),outline=color,width=2);draw.text((min(x+7,550),y-7),str(i+1),font=font,fill=color,stroke_width=1,stroke_fill='black')
        if path==reference:
            for x,y in PICKS:draw.line((x-5,y,x+5,y),fill='yellow',width=2);draw.line((x,y-5,x,y+5),fill='yellow',width=2)
        tile=Image.new('RGB',(576,1100),'#ece9e2');d=ImageDraw.Draw(tile);d.text((10,8),title,font=font,fill='#171717');tile.paste(im,(0,38));tiles.append(tile)
    board=Image.new('RGB',(1728,1185),'#ece9e2')
    for i,tile in enumerate(tiles):board.paste(tile,(i*576,0))
    draw=ImageDraw.Draw(board)
    for i,line in enumerate(['DIAGNÓSTICO37 — pontos e projeções, não um novo render/modelo. Câmera16 fixa;36 preservada.',f'Erro nos3pontos: atual {report["baseline_rmse_pixels"]:.1f}px; hipótese {cases["combined_translation"]["rmse_pixels"]:.1f}px. Não é validação independente.', 'Só3cantos manuais: translação/profundidade/altura acopladas; árvore oculta outras bordas. Não demonstra dimensões reais.', 'A hipótese não foi aplicada: qualquer correção deve incluir aberturas, fundo, lajes e apoios. Objetivo de igualdade incompleto.']):draw.text((12,1101+i*20),line,font=small,fill='#161616')
    board.save(OUT/'diagnostico-projecao-sacadas37.jpg',quality=95)
    for p,h in originals.items():assert SHA(p)==h,p
    print(json.dumps({'baseline_rmse_pixels':report['baseline_rmse_pixels'],'cases':cases,'sensitivity':report['sensitivity_uniform_perturbations80'],'board':str(OUT/'diagnostico-projecao-sacadas37.jpg'),'preserved':len(originals)},indent=2))

if __name__=='__main__':
    if sys.argv[1:]==['--selftest']:selftest()
    elif not sys.argv[1:]:selftest();run()
    else:raise SystemExit('No args or --selftest')
