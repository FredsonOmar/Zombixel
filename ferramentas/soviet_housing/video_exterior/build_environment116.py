"""116 local plaster normal-strength trial; accepted115sill and102window locked."""
from pathlib import Path
import copy,hashlib,json,os,runpy
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment116'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target=Path(os.environ.get('ENVIRONMENT116_OUT',str(OUT/'candidate'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned environment116 output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    required={Path(__file__).resolve(),*[Path(__file__).with_name(n).resolve() for n in ('build_bulb81.py','build_inward95.py')]};deps={Path(p).resolve():v for p,v in c.get('recipe_dependencies',{}).items()};assert required.issubset(deps),'Missing recipe dependencies'
    for p in required:assert sha(p)==deps[p],'Recipe dependency changed: '+str(p)
    for k in ('source_delivery','accepted_sill','reference'):assert sha(c[k])==c[k+'_sha256']
    for p,v in json.loads(Path(c['source_delivery']).read_text())['sources'].items():assert sha(p)==v
    for m in json.loads(Path(c['accepted_sill']).read_text())['models_preserved']:assert sha(m['path'])==m['sha256']
    assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256']
    rd=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')))['read'];encode=runpy.run_path(str(Path(__file__).with_name('build_inward95.py')))['encode'];outputs=[]
    for row in c['source_models']:
        assert sha(row['path'])==row['sha256'];old,blob=rd(row['path']);doc=copy.deepcopy(old);m=doc['materials'][74];assert m['name']=='first_window_environment103_fine_stucco' and m['normalTexture']=={'index':43,'texCoord':0,'scale':1.0};assert [(i,j,doc['accessors'][p['indices']]['count']//3) for i,mesh in enumerate(doc['meshes']) for j,p in enumerate(mesh['primitives']) if p.get('material')==74]==[(1,1,752)];m['normalTexture']['scale']=1.65;doc['nodes'][0]['extras']['environment116']={'scope':c['scope'],'material74_normal_strength_old':1.0,'material74_normal_strength_new':1.65,'affected_triangles':752,'geometry_changed':False,'all_albedos_roughness_images_exact115':True,'accepted_sill115_preserved':True,'historical_material74_extras_not_current_exclusive_scope':True,'visual_approval':'pending'};outputs.append((row['case'],Path(row['path']).name,encode(doc,blob)))
    target.mkdir()
    for case,name,data in outputs:
        folder=target/case;folder.mkdir();p=folder/name
        with p.open('xb') as f:f.write(data)
        print('ENVIRONMENT116_MODEL',case,p,sha(p),flush=True)
    for row in c['source_models']:assert sha(row['path'])==row['sha256']


if __name__=='__main__':main()
