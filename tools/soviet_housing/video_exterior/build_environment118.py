"""118 coarser clustered normal; all accepted geometry and previous images kept."""
from pathlib import Path
import copy,hashlib,json,os,runpy
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment118'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target=Path(os.environ.get('ENVIRONMENT118_OUT',str(OUT/'candidate'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned environment118 output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    required={Path(__file__).resolve(),*[Path(__file__).with_name(n).resolve() for n in ('build_bulb81.py','build_inward95.py','surface_environment118.py','surface_environment117.py','surface_environment110.py')]};deps={Path(p).resolve():v for p,v in c.get('recipe_dependencies',{}).items()};assert required.issubset(deps),'Missing recipe dependencies'
    for p in required:assert sha(p)==deps[p],'Recipe dependency changed: '+str(p)
    for k in ('source_delivery','accepted_sill','reference'):assert sha(c[k])==c[k+'_sha256']
    for p,v in json.loads(Path(c['source_delivery']).read_text())['sources'].items():assert sha(p)==v
    for row in json.loads(Path(c['accepted_sill']).read_text())['models_preserved']:assert sha(row['path'])==row['sha256']
    assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256']
    def load(n):return runpy.run_path(str(Path(__file__).with_name(n)))
    rd=load('build_bulb81.py')['read'];encode=load('build_inward95.py')['encode'];surface=load('surface_environment118.py');png=surface['png'](surface['normal_grain']());outputs=[]
    for row in c['source_models']:
        assert sha(row['path'])==row['sha256'];old,original=rd(row['path']);doc=copy.deepcopy(old);assert len(doc['images'])==len(doc['textures'])==45;mat=doc['materials'][74];assert mat['name']=='first_window_environment103_fine_stucco' and mat['normalTexture']=={'index':44,'texCoord':0,'scale':1.65};assert [(i,j,doc['accessors'][p['indices']]['count']//3) for i,m in enumerate(doc['meshes']) for j,p in enumerate(m['primitives']) if p.get('material')==74]==[(1,1,752)];assert doc['textures'][44]['sampler']==8
        blob=original+b'\0'*(-len(original)%4);view=len(doc['bufferViews']);doc['bufferViews'].append({'buffer':0,'byteOffset':len(blob),'byteLength':len(png)});blob+=png+b'\0'*(-len(png)%4);doc['images'].append({'name':'first_window_coarse118_authored_normal','mimeType':'image/png','bufferView':view});doc['textures'].append({'name':'first_window_coarse118_authored_normal','source':45,'sampler':8});mat['normalTexture']['index']=45;doc['nodes'][0]['extras']['environment118']={'scope':c['scope'],'normal_image':45,'normal_texture':45,'material':74,'all_prior_normals_preserved':True,'strength_unchanged116':1.65,'geometry_changed':False,'allcolor_roughness_acceptedwindow_sill115_exact':True,'kind':'Authoralcosmeticnormalonly,notmeshrelief/scan/measuredmaterial','visual_approval':'pending'};outputs.append((row['case'],Path(row['path']).name,encode(doc,blob)))
    target.mkdir()
    for case,name,data in outputs:
        folder=target/case;folder.mkdir();p=folder/name
        with p.open('xb') as f:f.write(data)
        print('ENVIRONMENT118_MODEL',case,p,sha(p),flush=True)
    for row in c['source_models']:assert sha(row['path'])==row['sha256']


if __name__=='__main__':main()
