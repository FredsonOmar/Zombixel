"""112 albedo coarse contrast only; geometry/normal and below-sill pixels locked."""
from pathlib import Path
import copy,hashlib,io,json,os,runpy
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment112'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target=Path(os.environ.get('ENVIRONMENT112_OUT',str(OUT/'candidate'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned environment112 output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    required={Path(__file__).resolve(),Path(__file__).with_name('build_patina79.py').resolve(),Path(__file__).with_name('surface_environment112.py').resolve(),Path(__file__).with_name('surface_environment110.py').resolve()};deps={Path(p).resolve():dig for p,dig in c.get('recipe_dependencies',{}).items()};assert required.issubset(deps),'Missing recipe dependencies'
    for p in required:assert sha(p)==deps[p],'Recipe dependency changed: '+str(p)
    for k in ('source_delivery','accepted_window','reference'):assert sha(c[k])==c[k+'_sha256']
    for p,dig in json.loads(Path(c['source_delivery']).read_text())['sources'].items():assert sha(p)==dig
    n=c['nominal'];assert sha(n['source_normal_patch_recipe'])==n['source_normal_patch_recipe_sha256'];assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256']
    def load(name):return runpy.run_path(str(Path(__file__).with_name(name)))
    helper=load('build_patina79.py');surface=load('surface_environment112.py');outputs=[]
    for row in c['source_models']:
        assert sha(row['path'])==row['sha256'];old,blob=helper['read_glb'](row['path']);doc=copy.deepcopy(old);mat=doc['materials'][74];assert mat['name']=='first_window_environment103_fine_stucco' and mat['pbrMetallicRoughness']['baseColorTexture']=={'index':40,'texCoord':2} and mat['normalTexture']=={'index':43,'texCoord':0,'scale':1.0};assert [(i,j) for i,m in enumerate(doc['meshes']) for j,p in enumerate(m['primitives']) if p['material']==74]==[(1,1)]
        with Image.open(io.BytesIO(helper['view_bytes'](doc,blob,doc['images'][40]['bufferView']))) as im:im.load();art,gain,allowed=surface['layers'](im)
        assert (gain[~allowed]==1).all();doc['nodes'][0]['extras']['environment112']={'scope':c['scope'],'image':40,'material':74,'baseColor_texCoord':2,'geometry_normal_roughness_exact':True,'old103and107description_historical':True,'secondary_tone_RNG_independent_of_height_and_light':True,'kind':'Authoredcoarsepigmentvaluehypothesis;NOTbakedshadows,scanoridentifiedmaterial','visual_approval':'pending'};outputs.append((row['case'],Path(row['path']).name,helper['replace_image'](doc,blob,40,surface['png'](art))))
    target.mkdir()
    for case,name,data in outputs:
        folder=target/case;folder.mkdir();p=folder/name
        with p.open('xb') as f:f.write(data)
        print('ENVIRONMENT112_MODEL',case,p,sha(p),flush=True)
    for row in c['source_models']:assert sha(row['path'])==row['sha256']


if __name__=='__main__':main()
