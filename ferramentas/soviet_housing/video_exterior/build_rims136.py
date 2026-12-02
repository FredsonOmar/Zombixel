"""136: three irregular radial rim profiles, no new grain RNG/density/height gain.
Source134 finish and132 topology remain; only local Z and derived frames change.
"""
from pathlib import Path
import copy,hashlib,json,os,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment136'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def revised_evaluator(path):
    source=Path(path).read_text()
    anchor="        a,b,c,d=row['tilt'];cap=np.minimum(.74+a*u+b*v,.80+c*u+d*v);shape=np.maximum(cap,0)*np.clip((1-distance)*5,0,1)"
    replacement="""        if 'rim_profile136' in row:
            theta=np.arctan2(v,u)%(2*np.pi)
            knots=np.asarray(row['rim_profile136'],dtype=float)
            scale=np.interp(theta,knots[:,0],knots[:,1],period=2*np.pi)
            # Only the outer shoulder/ramp changes. Preserve central cap profile.
            weight=np.clip((distance-.45)/.25,0,1)
            distance=distance*(1-weight)+distance/scale*weight
"""+anchor
    assert source.count(anchor)==1;edited=source.replace(anchor,replacement,1);assert edited.replace(replacement,anchor,1)==source
    ns={'__file__':str(path),'__name__':'rim136_evaluator'};exec(compile(edited,str(path),'exec'),ns)
    return ns['evaluate']


def main():
    target=Path(os.environ.get('RIMS136_OUT',str(OUT/'sample'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned136output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    for p,v in c['frozen_inputs'].items():assert sha(p)==v,p
    helper=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')));val=runpy.run_path(str(Path(__file__).with_name('build_patch127.py')))['values'];encode=runpy.run_path(str(Path(__file__).with_name('build_inward95.py')))['encode'];frames=runpy.run_path(str(Path(__file__).with_name('build_patch128.py')))['frames'];surface_path=Path(__file__).with_name('surface_local132.py');surface=runpy.run_path(str(surface_path))
    doc,blob=helper['read'](c['source_model']);doc=copy.deepcopy(doc);oldlength=len(blob);p=doc['meshes'][0]['primitives'][0];position=val(doc,blob,p['attributes']['POSITION']).copy();oldposition=position.copy();offset=c['outside_triangle_count']*3
    xy=position[offset:,:2].astype(float);base,records=surface['recipe']();groups=json.loads(Path(c['groups129_manifest']).read_text())['compound_cluster_records'];old=surface['evaluate'](xy,base,records,groups);modified=copy.deepcopy(records)
    for profile in c['rim_profiles']:modified[profile['record_index']]['rim_profile136']=profile['angle_radius_scale']
    new=revised_evaluator(surface_path)(xy,base,modified,groups)
    x0,x1,y0,y1=c['position_envelope'];edge=np.minimum.reduce((xy[:,0]-x0,x1-xy[:,0],xy[:,1]-y0,y1-xy[:,1]));weight=np.clip(edge/c['edge_fade_width'],0,1);delta=(new-old)*weight
    position[offset:,2]+=delta
    normal=val(doc,blob,p['attributes']['NORMAL']).copy();tangent=val(doc,blob,p['attributes']['TANGENT']).copy();nn,tt=frames(position,val(doc,blob,p['attributes']['TEXCOORD_0']))
    x0,x1,y0,y1=c['frame_envelope'];xyall=position[:,:2].astype(float);select=(xyall[:,0]>=x0)&(xyall[:,0]<=x1)&(xyall[:,1]>=y0)&(xyall[:,1]<=y1);normal[select]=nn[select];tangent[select]=tt[select]
    for key,data,kind in [('POSITION',position,'VEC3'),('NORMAL',normal,'VEC3'),('TANGENT',tangent,'VEC4')]:
        accessor,blob=helper['append'](doc,blob,data,kind)
        for primitive in doc['meshes'][0]['primitives']:primitive['attributes'][key]=accessor
    target.mkdir();path=target/'candidate136.glb'
    with path.open('xb') as f:f.write(encode(doc,blob))
    delta_export=position[:,2].astype(float)-oldposition[:,2];report={'path':str(path),'sha256':sha(path),'bytes':path.stat().st_size,'triangles':368000,'source_model':c['source_model'],'source_sha256':sha(c['source_model']),'generator_sha256':sha(__file__),'claim_sha256':sha(OUT/'claim.json'),'old_bin_prefix_bytes':oldlength,'changed_active_attributes':['POSITION.Z','NORMAL','TANGENT'],'rim_profiles':c['rim_profiles'],'latent_centers_radii_heights_caps_and_RNG_unchanged':True,'shoulder_only_change':'Distance remapped only after normalized.45, fully after.70; original cap function retained. Three rim footprints intentionally differ.','material_maps_oldUV_index_topology_preserved':True,'outside_triangle_count':c['outside_triangle_count'],'changed_position_corners':int(np.sum(delta_export!=0)),'deltaZ_range':[float(delta_export.min()),float(delta_export.max())],'integrated':False}
    with (target/'manifest.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2)
    print('RIMS136_BUILT',json.dumps(report),flush=True)


if __name__=='__main__':main()
