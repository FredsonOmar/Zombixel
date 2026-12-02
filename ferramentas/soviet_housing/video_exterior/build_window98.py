"""98 firstwindow analyticalglazing only, exactgeometry+oldresourcespreserved."""
from pathlib import Path
import copy,hashlib,json,os,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/window-first98'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target=Path(os.environ.get('WINDOW98_OUT',str(OUT/'candidate'))).resolve()
    if not target.is_relative_to(OUT.resolve()) or target==OUT.resolve() or target.exists():raise RuntimeError('Fresh owned98 output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    for key in ('reference','secondary_reference','previous_delivery','top_approval','door_closure','cabinet_closure','canonical_receipt'):assert sha(c[key])==c[key+'_sha256']
    assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256']
    for p,digest in json.loads(Path(c['previous_delivery']).read_text())['sources'].items():assert sha(p)==digest
    h=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')),run_name='window98buffers');rd=runpy.run_path(str(Path(__file__).with_name('build_door86.py')),run_name='window98reader')['accessor'];encode=runpy.run_path(str(Path(__file__).with_name('build_inward95.py')),run_name='window98encode')['encode'];outputs=[]
    for row in c['source_models']:
        assert sha(row['path'])==row['sha256'];old,original=h['read'](row['path']);doc=copy.deepcopy(old);blob=original;count=0
        for selected in c['selection']:
            mi,pi=selected['mi'],selected['pi'];p=old['meshes'][mi]['primitives'][pi];role=old['materials'][p['material']]['name'];assert role==selected['role'];ix=rd(old,original,p['indices']).reshape(-1,3);ps=rd(old,original,p['attributes']['POSITION']);tri=ps[ix]
            mask=((tri[:,:,0]>6.97)&(tri[:,:,0]<8.03)&(tri[:,:,1]>4.08)&(tri[:,:,1]<5.37)&(tri[:,:,2]>4.14)&(tri[:,:,2]<4.16)).all(axis=1);assert int(mask.sum())==28
            data=c['targets'][role];mat=copy.deepcopy(old['materials'][p['material']]);mat['name']=data['name'];mat['pbrMetallicRoughness']['baseColorFactor']=data['baseColorFactor'];mat['pbrMetallicRoughness']['roughnessFactor']=data['roughnessFactor'];mat['extras']={'scope':'ONE firstcentralwindow pane, local98neutralopacity+specularstrengthtrial. ExistingalphaBLEND retained; localKHR_materials_specular only. No addedreflectionpattern/texture/hiddenroom, physicaltransmissionnotreconstructed.'};material=len(doc['materials']);doc['materials'].append(mat)
            mat.setdefault('extensions',{})['KHR_materials_specular']={'specularFactor':data['specularFactor']}
            doc.setdefault('extensionsUsed',[])
            if 'KHR_materials_specular' not in doc['extensionsUsed']:doc['extensionsUsed'].append('KHR_materials_specular')
            if mask.all():doc['meshes'][mi]['primitives'][pi]['material']=material
            else:
                oldpart=doc['meshes'][mi]['primitives'][pi];oldpart['indices'],blob=h['append'](doc,blob,ix[~mask].ravel(),'SCALAR','<u4',34963);part=copy.deepcopy(p);part['material']=material;part['indices'],blob=h['append'](doc,blob,ix[mask].ravel(),'SCALAR','<u4',34963);doc['meshes'][mi]['primitives'].append(part)
            count+=int(mask.sum())
        assert count==56;doc['nodes'][0]['extras']['first_window98']={'scope':c['scope'],'triangles_reassigned':count,'materials_added':2,'scope_bounds':[[6.98,4.09,4.141],[8.02,5.36,4.159]],'old_component_materials':'Constructionmetadata retainedashistory; selectedfirstwindowglazingrolesoverridden98.'};outputs.append((row['case'],Path(row['path']).name,encode(doc,blob)))
    target.mkdir()
    for case,name,data in outputs:
        folder=target/case;folder.mkdir();p=folder/name
        with p.open('xb') as f:f.write(data)
        print('WINDOW98_MODEL',case,p,sha(p),'changedglazingtriangles',56,flush=True)
    for row in c['source_models']:assert sha(row['path'])==row['sha256']


if __name__=='__main__':main()
