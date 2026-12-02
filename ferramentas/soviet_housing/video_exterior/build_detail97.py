"""97 visible cabinet detail;96 layout retained, surrounding GLB unchanged."""
from pathlib import Path
import copy,hashlib,json,math,os,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/panel-detail97'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def chamfer(lo,hi):
    x,y,z=lo;X,Y,Z=hi;b=min((X-x)*.14,(Y-y)*.14,.0014);depth=min((Z-z)*.24,.0011)
    def ring(inset,height):
        a,c=x+inset,X-inset;d,f=y+inset,Y-inset
        return [np.array(p) for p in ((a+b,d,height),(c-b,d,height),(c,d+b,height),(c,f-b,height),(c-b,f,height),(a+b,f,height),(a,f-b,height),(a,d+b,height))]
    rings=[ring(0,z),ring(0,Z-depth),ring(b*.65,Z)];t=[]
    for f in range(1,7):t.extend(([rings[0][0],rings[0][f+1],rings[0][f]],[rings[-1][0],rings[-1][f],rings[-1][f+1]]))
    for low,high in zip(rings,rings[1:]):
        for a in range(8):
            b=(a+1)%8;t.extend(([low[a],low[b],high[b]],[low[a],high[b],high[a]]))
    return t


def disc(cx,cy,z,Z,radius):
    low=[np.array((cx+radius*math.cos(2*math.pi*i/16),cy+radius*math.sin(2*math.pi*i/16),z)) for i in range(16)]
    high=[p+np.array((0,0,Z-z)) for p in low];t=[]
    for i in range(16):
        j=(i+1)%16;t.extend(([np.array((cx,cy,z)),low[j],low[i]],[np.array((cx,cy,Z)),high[i],high[j]],[low[i],low[j],high[j]],[low[i],high[j],high[i]]))
    return t


def annulus(cx,cy,z,Z,inner,outer):
    rings=[[np.array((cx+r*math.cos(2*math.pi*i/16),cy+r*math.sin(2*math.pi*i/16),depth)) for i in range(16)] for r,depth in ((outer,z),(outer,Z),(inner,Z),(inner,z))];t=[]
    for i in range(16):
        j=(i+1)%16
        for a,b in zip(rings,rings[1:]+rings[:1]):t.extend(([a[i],a[j],b[j]],[a[i],b[j],b[i]]))
    return t


def additions(cube):
    pieces=[]
    def rect(name,x,X,y,Y,z,Z,role='plate'):pieces.append((name,cube((x,y,z),(X,Y,Z)),role))
    def frame(name,x,X,y,Y,z,Z,w,role='plate'):
        rect(name+'_left',x,x+w,y,Y,z,Z,role);rect(name+'_right',X-w,X,y,Y,z,Z,role)
        rect(name+'_top',x+w,X-w,Y-w,Y,z,Z,role);rect(name+'_bottom',x+w,X-w,y,y+w,z,Z,role)
    frame('lower_plate_edge',5.387,5.973,1.863,2.197,4.754,4.757,.0035)
    rect('lower_plate_vertical_joint',5.600,5.602,1.864,2.196,4.754,4.755,'dark')
    frame('paper_retainer',5.407,5.592,1.908,2.166,4.760,4.7615,.0018)
    frame('meter_bezel',5.436,5.542,2.432,2.512,4.768,4.771,.003)
    frame('meter_case_edge',5.397,5.579,2.391,2.547,4.760,4.763,.0023)
    for j,(x,y,z,r) in enumerate(((5.421,2.175,4.754,.004),(5.555,2.208,4.762,.0035),(5.684,1.778,4.742,.0025))):pieces.append(('visible_fastener%d'%j,disc(x,y,z,z+.0024,r),'fastener'))
    pieces.append(('indicator_rim',annulus(5.691,2.149,4.754,4.757,.006,.008),'plate'))
    for i,x in enumerate((5.44,5.468)):rect('meter_upper_mark%d'%i,x,x+.009,2.526,2.529,4.760,4.7605,'dark')
    return pieces


def embed(doc,blob,name,image,png):
    blob+=b'\0'*(-len(blob)%4);payload=png(image);view=len(doc['bufferViews']);doc['bufferViews'].append({'buffer':0,'byteOffset':len(blob),'byteLength':len(payload)})
    imageidx=len(doc['images']);doc['images'].append({'name':name,'mimeType':'image/png','bufferView':view});sampler=len(doc.setdefault('samplers',[]));doc['samplers'].append({'magFilter':9729,'minFilter':9987,'wrapS':33071,'wrapT':33071});texture=len(doc['textures']);doc['textures'].append({'name':name,'source':imageidx,'sampler':sampler});return texture,blob+payload


def main():
    target=Path(os.environ.get('DETAIL97_OUT',str(OUT/'candidate'))).resolve()
    if not target.is_relative_to(OUT.resolve()) or target==OUT.resolve() or target.exists():raise RuntimeError('Fresh owned97 output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    for key in ('reference','previous_delivery','previous_board','top_approval','door_closure','canonical_receipt'):assert sha(c[key])==c[key+'_sha256']
    assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256']
    for p,dig in json.loads(Path(c['previous_delivery']).read_text())['sources'].items():assert sha(p)==dig
    helper=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')),run_name='detail97buffers');rd=runpy.run_path(str(Path(__file__).with_name('build_door86.py')),run_name='detail97reader')['accessor']
    prior=runpy.run_path(str(Path(__file__).with_name('build_panel96.py')),run_name='detail97cube');encode=runpy.run_path(str(Path(__file__).with_name('build_inward95.py')),run_name='detail97encode')['encode'];surface=runpy.run_path(str(Path(__file__).with_name('panel_surface97.py')),run_name='detail97surface');outputs=[]
    for row in c['source_models']:
        assert sha(row['path'])==row['sha256'];old,original=helper['read'](row['path']);doc=copy.deepcopy(old);blob=original
        # Reuse the exact96 mesh slots instead of leaving empty primitives.
        changes=[]
        for mi,m in enumerate(old['meshes']):
            name=m['name'];pr=m['primitives'][0]
            if name.startswith('primary_panel96_key') and len(name)==len('primary_panel96_key00') and name[-2:].isdigit() or name=='primary_panel96_dark_middle_module':
                ps=rd(old,original,pr['attributes']['POSITION']);geometry=chamfer(ps.min(axis=0),ps.max(axis=0))
            elif name.startswith('primary_panel96_paper_line'):
                group=int(name[-2:]);geometry=[]
                for line in range(3):
                    y=1.931+group*.025+line*.005
                    geometry+=prior['cube']((5.431,y,4.760),(5.566-((group+line)%4)*.012,y+.00075,4.7606))
            elif name=='primary_panel96_lower_small_indicator':geometry=disc(5.691,2.149,4.754,4.762,.006)
            else:continue
            blob=helper['add_mesh'](doc,blob,name,geometry,pr['material'],reuse_mesh=mi);node=next(n for n in doc['nodes'] if n.get('mesh')==mi);node['extras']={'scope':'Local97 sameenvelopefrontdetail. Cosmetic only; no deviceidentity/functions.'};changes.append(name)
        assert len(changes)==22
        roles={key:next(i for i,m in enumerate(doc['materials']) if m['name']==name) for key,name in (('plate','panel96_plate'),('dark','recess_shadow'))}
        roles['fastener']=len(doc['materials']);doc['materials'].append({'name':'panel97_fastener','pbrMetallicRoughness':{'baseColorFactor':[.27,.21,.11,1],'metallicFactor':.45,'roughnessFactor':.72},'extras':{'scope':'Three approximate visiblefrontfastenerheads; no hiddenfixing reconstruction.'}})
        additions97=additions(prior['cube'])
        for name,geometry,role in additions97:
            blob=helper['add_mesh'](doc,blob,'primary_panel97_'+name,geometry,roles[role]);doc['nodes'][-1]['extras']={'scope':'Visiblecosmetic97frontedge/mark/head; no hiddenassembly.'}
        mapping={}
        for role in ('brown','plate','paper'):
            image,rough=surface['artwork'](role);color,blob=embed(doc,blob,'panel97_'+role+'_authored_color',image,surface['png']);roughtex=None
            if role!='paper':roughtex,blob=embed(doc,blob,'panel97_'+role+'_authored_roughness',rough,surface['png'])
            origin=next(i for i,m in enumerate(doc['materials']) if m['name']=='panel96_'+role);mat=copy.deepcopy(doc['materials'][origin]);mat['name']='panel97_'+role+'_front_finish';pbr=mat['pbrMetallicRoughness'];pbr['baseColorFactor']=[1,1,1,1];pbr['baseColorTexture']={'index':color,'texCoord':1}
            if roughtex is not None:pbr['roughnessFactor']=1;pbr['metallicRoughnessTexture']={'index':roughtex,'texCoord':1}
            mat['extras']={'scope':'OnlycabinetpositiveZfaces. Localauthoredgrain/scuffs and roughness, no photographictexture/no physicaldamage or normalmap. Untexturedfaces retain96finish.'};mapping[origin]=len(doc['materials']);doc['materials'].append(mat)
        textured=0
        for mi,m in enumerate(list(doc['meshes'])):
            if not m['name'].startswith(('primary_panel96_','primary_panel97_')):continue
            pieces=[]
            for pr in m['primitives']:
                if pr['material'] not in mapping:pieces.append(pr);continue
                ix=rd(doc,blob,pr['indices']).reshape(-1,3);normal=rd(doc,blob,pr['attributes']['NORMAL']);front=(normal[ix][:,:,2]>.99999).all(axis=1)
                if not front.any():pieces.append(pr);continue
                q=copy.deepcopy(pr);ps=rd(doc,blob,pr['attributes']['POSITION']);uv=np.column_stack(((ps[:,0]-5.36)/.64,(2.58-ps[:,1])/1.08));q['attributes']['TEXCOORD_1'],blob=helper['append'](doc,blob,uv,'VEC2');q['material']=mapping[pr['material']];q['indices'],blob=helper['append'](doc,blob,ix[front].ravel(),'SCALAR','<u4',34963)
                if not front.all():
                    p=copy.deepcopy(pr);p['indices'],blob=helper['append'](doc,blob,ix[~front].ravel(),'SCALAR','<u4',34963);pieces.append(p)
                pieces.append(q);textured+=int(front.sum())
            doc['meshes'][mi]['primitives']=pieces
        doc['nodes'][0]['extras']['panel_detail97']={'scope':c['scope'],'replaced_meshes':changes,'added_parts':len(additions97),'textured_front_triangles':textured,'images_added':5,'materials_added':4,'no_readable_text':True}
        outputs.append((row['case'],Path(row['path']).name,encode(doc,blob)))
    target.mkdir()
    for case,name,data in outputs:
        folder=target/case;folder.mkdir();path=folder/name
        with path.open('xb') as f:f.write(data)
        print('DETAIL97_MODEL',case,path,sha(path),'replaced',len(changes),'added_parts',len(additions97),'textured_front_triangles',textured,flush=True)


if __name__=='__main__':main()
