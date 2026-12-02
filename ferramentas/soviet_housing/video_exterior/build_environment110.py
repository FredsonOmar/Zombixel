"""110 dedicated sharper cosmetic normal; old shared return normal retained."""
from pathlib import Path
import copy,hashlib,json,os,runpy
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment110'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target=Path(os.environ.get('ENVIRONMENT110_OUT',str(OUT/'candidate'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned environment110 output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    for k in ('source_delivery','accepted_window','reference'):assert sha(c[k])==c[k+'_sha256']
    for p,dig in json.loads(Path(c['source_delivery']).read_text())['sources'].items():assert sha(p)==dig
    assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256']
    def load(n):return runpy.run_path(str(Path(__file__).with_name(n)))
    h=load('build_bulb81.py');encode=load('build_inward95.py')['encode'];surface=load('surface_environment110.py');png=surface['png'](surface['normal_grain']());outputs=[]
    for row in c['source_models']:
        assert sha(row['path'])==row['sha256'];old,original=h['read'](row['path']);doc=copy.deepcopy(old);assert len(doc['images'])==len(doc['textures'])==43;mat=doc['materials'][74];assert mat['name']=='first_window_environment103_fine_stucco' and mat['normalTexture']=={'index':41,'texCoord':0,'scale':1.0};assert doc['materials'][75]['normalTexture']=={'index':41,'texCoord':0,'scale':.12};assert [(i,j) for i,m in enumerate(doc['meshes']) for j,p in enumerate(m['primitives']) if p['material']==74]==[(1,1)]
        assert doc['textures'][41]['sampler']==8 and doc['samplers'][8]['wrapS']==doc['samplers'][8]['wrapT']==10497
        blob=original+b'\0'*(-len(original)%4);view=len(doc['bufferViews']);doc['bufferViews'].append({'buffer':0,'byteOffset':len(blob),'byteLength':len(png)});blob+=png+b'\0'*(-len(png)%4);doc['images'].append({'name':'first_window_granular110_authored_normal','mimeType':'image/png','bufferView':view});doc['textures'].append({'name':'first_window_granular110_authored_normal','source':43,'sampler':8});mat['normalTexture']['index']=43
        doc['nodes'][0]['extras']['environment110']={'scope':c['scope'],'normal_image':43,'normal_texture':43,'material':74,'old103normal_retained_for_104returns':True,'geometry_changed':False,'color_and_roughness_exact':True,'old103description_historical':True,'kind':'Authoralcosmeticnormalonly,notmeshrelief/scannedmaterial/physicalroughnessmeasurement','visual_approval':'pending'};outputs.append((row['case'],Path(row['path']).name,encode(doc,blob)))
    target.mkdir()
    for case,name,data in outputs:
        folder=target/case;folder.mkdir();p=folder/name
        with p.open('xb') as f:f.write(data)
        print('ENVIRONMENT110_MODEL',case,p,sha(p),flush=True)
    for row in c['source_models']:assert sha(row['path'])==row['sha256']


if __name__=='__main__':main()
