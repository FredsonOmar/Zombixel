"""Independent unculled-ray supplement and preservation checks for diagnosis55."""
import datetime,hashlib,io,json,sys
from pathlib import Path
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-55'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    target=OUT/'validation-layers55.json'
    if target.exists():raise RuntimeError('Immutable validation55 exists')
    data=json.loads((OUT/'layers-diagnosis55.json').read_text());checks=[]
    def check(name,value):
        if not value:raise AssertionError(name)
        checks.append(name)
    check('all396frozenhashes',len(data['preserved_hashes'])==396 and all(sha(p)==h for p,h in data['preserved_hashes'].items()))
    check('diagnostic_source_hash',all(sha(p)==h for p,h in data['scripts'].items()))
    check('grid_counts_exact',sum(data['first_hit_pixel_counts'].values())==data['pixel_grid'][0]*data['pixel_grid'][1])
    check('final_atlas_recomposition_exact',data['exact_full_atlas_recomposed'] is True)
    sys.path[:0]=[str(ROOT/'ferramentas/soviet_housing'),str(ROOT/'ferramentas/soviet_housing/video_exterior')]
    from validate import Audit
    from diagnose_stack37 import projection
    a=Audit(Path(data['model']));r=a.run();check('actual53resource_errors_zero',not r['errors']);check('same_canonical_model',sha(a.path)==data['model_sha256'])
    with Image.open(io.BytesIO(bytes(a.view(a.doc['images'][4]['bufferView'])[0]))) as im:im.load();actual=im.convert('RGB')
    check('recomposed_final_pixel_hash_equals_real_atlas4',hashlib.sha256(actual.tobytes()).hexdigest()==data['full_stage_pixel_sha256']['03_after_head34'])
    check('stage_order_and_changes',list(data['full_stage_pixel_sha256'])==['00_exposure_before_repairs','01_initial_repair_fields','02_after_patch13','03_after_head34'] and all(r['changed_crop_pixels']>0 for r in data['stage_crop_deltas']))
    tris=[];roles=[]
    for mesh in a.doc['meshes']:
        for prim in mesh['primitives']:
            ps=np.array(a.accessor(prim['attributes']['POSITION'])[1]);idx=np.array(a.accessor(prim['indices'])[1]).ravel().reshape(-1,3);tri=ps[idx];tris.extend(tri);roles.extend([a.doc['materials'][prim['material']]['name']]*len(tri))
    tris=np.array(tris);v0=tris[:,0];e1=tris[:,1]-v0;e2=tris[:,2]-v0
    fit=json.loads((OUT.parent/'review-16/camera-fit16-constrained.json').read_text());cam=np.array(fit['camera_xyz']);org=cam[[0,2,1]]*np.array([1,1,-1]);ss=org-v0;qq=np.cross(ss,e1);q_e2=np.einsum('ij,ij->i',e2,qq);probes=[]
    for p in data['probes']:
        x,y=p['pixel'];dw=np.array(fit['camera_forward'])+(x-288)/fit['focal_pixels']*np.array(fit['camera_right'])-(y-512)/fit['focal_pixels']*np.array(fit['camera_up']);d=dw[[0,2,1]]*np.array([1,1,-1]);d/=np.linalg.norm(d)
        hh=np.cross(np.broadcast_to(d,e2.shape),e2);det=np.einsum('ij,ij->i',e1,hh);inv=np.divide(1.,det,out=np.zeros_like(det),where=abs(det)>1e-10);u=inv*np.einsum('ij,ij->i',ss,hh);v=inv*(qq@d);tt=inv*q_e2
        valid=(abs(det)>1e-10)&(u>=-1e-8)&(v>=-1e-8)&(u+v<=1+1e-8)&(tt>1e-5);ii=np.where(valid)[0];assert len(ii);k=ii[np.argmin(tt[ii])];xyz=org+tt[k]*d
        check('unculled_firsthit_'+str(x)+'_'+str(y),roles[k]==p['first_hit_material'] and np.max(np.abs(xyz-p['point_gltf']))<1e-6)
        world=xyz[[0,2,1]]*np.array([1,-1,1]);projected=projection(world[None,:],fit)[0]
        check('hit_projection_roundtrip_'+str(x)+'_'+str(y),np.max(np.abs(projected-[x,y]))<1e-6)
        probes.append({'pixel':[x,y],'unculled_material':roles[k],'point':xyz.tolist(),'all_triangles_checked':len(tris)})
    check('facade_uv_mapping_accuracy',data['uv1_world_mapping_max_abs_error']<2e-7)
    for board in data['boards']:
        check('boardhash_'+Path(board['path']).name,sha(board['path'])==board['sha256'])
        with Image.open(board['path']) as im:im.load();check('boarddimensions_'+Path(board['path']).name,list(im.size)==board['dimensions'])
    check('STOPretained',Path('C:/Projects/regression-automation/state/STOP').exists())
    check('no55GLBpublication',not (OUT/'final-review-55.json').exists() and not list(OUT.glob('*.glb')))
    result={'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'diagnostic checks passed, no model changes','check_count':len(checks),'checks':checks,'unculled_probe_rechecks':probes,'report_sha256':sha(OUT/'layers-diagnosis55.json'),'validator_sha256':sha(__file__),'limits':['Eight selectedpointunculledcontrols, notall14214pixels independently rerun.','Firstgeometrichitnotopticalvisibility ofalpha orrenderedshading.','Exactrecompositionvalidatesthisinstrumentation, notindependentconstructionorreferencefidelity.']}
    with target.open('x',encoding='utf-8') as f:json.dump(result,f,indent=2,ensure_ascii=False)
    print('LAYERS55_VALIDATION_OK',len(checks),'checks',len(probes),'unculled probes',len(tris),'real model triangles')
if __name__=='__main__':main()
