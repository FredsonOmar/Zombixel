"""Known convex hill through GLB importer: geometry vs derivative normal controls.
Isolated synthetic evidence only, not a building asset or material fidelity test.
"""
from pathlib import Path
import hashlib,io,json,runpy
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment122'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def field(x,y):
    # Positive asymmetric hill, analytically known gradient in actual positions.
    q=((x-.84)/.36)**2+((y-1.18)/.49)**2
    z=.16*np.exp(-q)
    return z,-2*(x-.84)/.36**2*z,-2*(y-1.18)/.49**2*z


def build_controls():
    folder=OUT/'synthetic-controls';assert not folder.exists();folder.mkdir()
    helper=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')));encode=runpy.run_path(str(Path(__file__).with_name('build_inward95.py')))['encode'];size=512
    u,v=np.meshgrid((np.arange(size)+.5)*2/size,(np.arange(size)+.5)*2/size);_,dx,dy=field(u,v);normal=np.stack((-dx,-dy,np.ones_like(dx)),axis=2);normal/=np.linalg.norm(normal,axis=2)[:,:,None];rows=[]
    for case in ('geometry','normal_current','normal_flip_green'):
        doc={'asset':{'version':'2.0'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'name':case,'mesh':0}],'meshes':[],'buffers':[{'byteLength':0}],'bufferViews':[],'accessors':[],'materials':[{'name':case,'pbrMetallicRoughness':{'baseColorFactor':[.5,.5,.5,1],'metallicFactor':0,'roughnessFactor':1}}]};blob=b''
        n=129 if case=='geometry' else 2;x,y=np.meshgrid(np.linspace(0,2,n),np.linspace(0,2,n));z,gx,gy=field(x,y);z=z if case=='geometry' else np.zeros_like(z);norm=np.stack((-gx,-gy,np.ones_like(gx)),axis=2) if case=='geometry' else np.tile((0.,0.,1.),(n,n,1));norm/=np.linalg.norm(norm,axis=2)[:,:,None];positions=np.stack((x,y,z),axis=2).reshape(-1,3);norm=norm.reshape(-1,3);tangent=np.tile((1.,0.,0.),(len(norm),1));tangent-=norm*np.sum(tangent*norm,axis=1)[:,None];tangent/=np.linalg.norm(tangent,axis=1)[:,None];tangent=np.column_stack((tangent,np.ones(len(norm))));uv=np.stack((x/2,y/2),axis=2).reshape(-1,2);indices=[]
        for j in range(n-1):
            for i in range(n-1):
                a=j*n+i;indices.extend((a,a+1,a+n+1,a,a+n+1,a+n))
        attrs={}
        for name,values,kind in [('POSITION',positions,'VEC3'),('NORMAL',norm,'VEC3'),('TANGENT',tangent,'VEC4'),('TEXCOORD_0',uv,'VEC2')]:attrs[name],blob=helper['append'](doc,blob,values,kind)
        idx,blob=helper['append'](doc,blob,np.asarray(indices,dtype='<u4'),'SCALAR','<u4',34963);doc['meshes']=[{'name':case,'primitives':[{'attributes':attrs,'indices':idx,'material':0}]}]
        if case!='geometry':
            a=np.rint((normal*.5+.5)*255).clip(0,255).astype(np.uint8)
            if case=='normal_flip_green':a[:,:,1]=255-a[:,:,1]
            b=io.BytesIO();Image.fromarray(a).save(b,format='PNG');payload=b.getvalue();blob+=b'\0'*(-len(blob)%4);iv=len(doc['bufferViews']);doc['bufferViews'].append({'buffer':0,'byteOffset':len(blob),'byteLength':len(payload)});blob+=payload;doc['images']=[{'name':case,'mimeType':'image/png','bufferView':iv}];doc['samplers']=[{'wrapS':33071,'wrapT':33071,'magFilter':9729,'minFilter':9729}];doc['textures']=[{'source':0,'sampler':0}];doc['materials'][0]['normalTexture']={'index':0,'scale':1.0,'texCoord':0}
        p=folder/(case+'.glb');assert not p.exists();p.write_bytes(encode(doc,blob));rows.append({'case':case,'model':str(p),'model_sha256':sha(p)})
    return rows


def main():
    import bpy
    from mathutils import Vector
    c=json.loads((OUT/'claim.json').read_text());assert sha(c['source_delivery'])==c['source_delivery_sha256'];assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256']
    rows=build_controls();arrays={}
    for row in rows:
        bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False);bpy.ops.import_scene.gltf(filepath=row['model']);obj=next(o for o in bpy.context.scene.objects if o.type=='MESH');mat=obj.data.materials[0];mat.use_nodes=True;nodes=mat.node_tree.nodes;links=mat.node_tree.links;normals=[n for n in nodes if n.type=='NORMAL_MAP'];probe={}
        if normals:
            output=normals[0].outputs['Normal'];probe={'uv_map':normals[0].uv_map,'image':normals[0].inputs['Color'].links[0].from_node.image.name,'strength':normals[0].inputs['Strength'].default_value,'uv_first':[list(loop.uv) for loop in obj.data.uv_layers[0].data[:3]]}
        else:output=nodes.new('ShaderNodeNewGeometry').outputs['Normal']
        mul=nodes.new('ShaderNodeVectorMath');mul.operation='MULTIPLY';mul.inputs[1].default_value=(.5,.5,.5);links.new(output,mul.inputs[0]);add=nodes.new('ShaderNodeVectorMath');add.operation='ADD';add.inputs[1].default_value=(.5,.5,.5);links.new(mul.outputs[0],add.inputs[0]);em=nodes.new('ShaderNodeEmission');links.new(add.outputs[0],em.inputs[0]);out=next(n for n in nodes if n.type=='OUTPUT_MATERIAL');links.new(em.outputs[0],out.inputs['Surface'])
        scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=1;scene.cycles.use_denoising=False;scene.render.resolution_x=512;scene.render.resolution_y=512;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False;scene.view_settings.view_transform='Standard';scene.view_settings.exposure=0;scene.view_settings.gamma=1
        camdata=bpy.data.cameras.new('polarity_camera');cam=bpy.data.objects.new('polarity_camera',camdata);scene.collection.objects.link(cam);cam.location=(1,-5,1);cam.rotation_euler=(Vector((1,0,1))-cam.location).to_track_quat('-Z','Y').to_euler();camdata.type='ORTHO';camdata.ortho_scale=2;scene.camera=cam
        p=OUT/'synthetic-controls'/(row['case']+'-world-normal.png');assert not p.exists();scene.render.filepath=str(p);bpy.ops.render.render(write_still=True)
        # Read saved pixels, not a possibly empty Render Result in background mode.
        image=bpy.data.images.load(str(p),check_existing=False);a=np.asarray(image.pixels[:],dtype=float).reshape(512,512,4)[:,:,:3];arrays[row['case']]=a;row.update(render=str(p),render_sha256=sha(p),import_probe=probe);bpy.data.images.remove(image)
    truth=arrays['geometry'];metrics={}
    # Central region includes both slopes, asymmetric apex and both x/y signals.
    sl=(slice(48,464),slice(48,464));signal=np.abs(truth[sl]-np.array((.5,0.,.5)))
    for case in ('normal_current','normal_flip_green'):
        delta=np.abs(arrays[case][sl]-truth[sl]);metrics[case]={'MAE':float(delta.mean()),'MAE_xyz':delta.mean(axis=(0,1)).tolist(),'p99':float(np.quantile(delta,.99))}
    report={'purpose':'Syntheticpolaritycontrolnotactualbuildingappearance','rows':rows,'metrics':metrics,'adapter_sha256':sha(__file__),'known_positive_hill':{'amplitude':.16,'center':[.84,1.18],'radii':[.36,.49],'convention':'normal(-dHdx,-dHdy,1),texturearrayrowincreaseswithGLBv,UV=(x/2,y/2);sameplanarUVbasisasplaster'},'sources_preserved':all(sha(m['path'])==m['sha256'] for m in c['source_models'])};p=OUT/'synthetic-controls/control-result.json';assert not p.exists();p.write_text(json.dumps(report,indent=2),encoding='utf-8');print('POLARITY122_RESULT',metrics,flush=True)


if __name__=='__main__':main()
