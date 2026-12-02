"""107 atlas-only artistic below-sill dark-value diagnostic, geometry exact."""
from pathlib import Path
import copy,hashlib,io,json,os,runpy
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment107'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target=Path(os.environ.get('ENVIRONMENT107_OUT',str(OUT/'candidate'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned environment107 output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    for key in ('source_delivery','accepted_window','reference'):assert sha(c[key])==c[key+'_sha256']
    for p,dig in json.loads(Path(c['source_delivery']).read_text())['sources'].items():assert sha(p)==dig
    assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256']
    def load(n):return runpy.run_path(str(Path(__file__).with_name(n)))
    helper=load('build_patina79.py');surface=load('surface_environment107.py');outputs=[]
    for row in c['source_models']:
        assert sha(row['path'])==row['sha256'];old,blob=helper['read_glb'](row['path']);doc=copy.deepcopy(old)
        mat=doc['materials'][74];assert mat['name']=='first_window_environment103_fine_stucco';tex=mat['pbrMetallicRoughness']['baseColorTexture'];assert tex=={'index':40,'texCoord':2};ii=doc['textures'][tex['index']]['source'];assert ii==40
        assert [(i,j) for i,m in enumerate(doc['meshes']) for j,p in enumerate(m['primitives']) if p['material']==74]==[(1,1)]
        with Image.open(io.BytesIO(helper['view_bytes'](doc,blob,doc['images'][ii]['bufferView']))) as im:im.load();art,alpha,allowed=surface['layers'](im)
        assert (alpha[~allowed]==0).all()
        doc['nodes'][0]['extras']['environment107']={'scope':c['scope'],'image':40,'material':74,'baseColor_texCoord':2,'geometry_changed':False,'normal_roughness_shader_exact':True,'source103_usage_description_historical':True,'observed_dark_area_cause':'unknown; color-onlyartisticapproximationnotphysicalattribution','visual_approval':'pending'}
        outputs.append((row['case'],Path(row['path']).name,helper['replace_image'](doc,blob,ii,surface['png'](art))))
    target.mkdir()
    for case,name,data in outputs:
        folder=target/case;folder.mkdir();p=folder/name
        with p.open('xb') as f:f.write(data)
        print('ENVIRONMENT107_MODEL',case,p,sha(p),flush=True)
    for row in c['source_models']:assert sha(row['path'])==row['sha256']


if __name__=='__main__':main()
