"""Actual GLB PBR slots/pixels, per-triangle roles and transformed normals."""
from pathlib import Path
import hashlib,importlib.util,io,json,sys
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
def load(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def inspect(path):
    shared=load('curb_shared_resources',ROOT/'ferramentas/neighborhood_garage_row/audit_export.py');r=shared.audit(path)
    parser=load('curb_material_parser',ROOT/'ferramentas/fuel_station/validate.py');a=parser.Audit(path);parsed=a.run();errors=list(parsed['errors'])+list(parsed['warnings']);mats=a.doc['materials'];names={m['name']:i for i,m in enumerate(mats)}
    if set(names)!={'Asphalt 03','Dirty concrete','Curb pale concrete'} or len(a.doc.get('images',[]))!=6:errors.append('Expected3materials/6images')
    def pixels(texture):
        im=a.doc['images'][a.doc['textures'][texture['index']]['source']]
        raw=a.read_uri(im['uri']) if 'uri' in im else a.view(im['bufferView'])[0]
        with Image.open(io.BytesIO(raw)) as image:image.load();return np.array(image.convert('RGB'))
    rows=[]
    for name,family,derived in (('Asphalt 03','asphalt_03','asphalt_gray'),('Dirty concrete','dirty_concrete','concrete_soft')):
        mat=mats[names[name]];p=mat['pbrMetallicRoughness'];normal=mat['normalTexture']
        files={'baseColorTexture':ROOT/f'assets/environment_3d/urban_street_kit/derived/{derived}.png','normalTexture':ROOT/f'assets/residential_quality/textures/{family}/{family}_nor_gl_1k.jpg','metallicRoughnessTexture':ROOT/f'assets/residential_quality/textures/{family}/{family}_rough_1k.jpg'}
        if p.get('metallicFactor',1)!=0 or abs(normal.get('scale',1)-.65)>1e-6:errors.append('Wrong PBR scalar '+name)
        for slot,source in files.items():
            actual=pixels(normal if slot=='normalTexture' else p[slot])
            with Image.open(source) as im:im.load();expected=np.array(im.convert('RGB'))
            if slot=='metallicRoughnessTexture':
                # Existing source roughness files are grayscale RGB. Exporter
                # packs the consumed roughness into G; R/B are other channels.
                with Image.open(source) as im:expected_channel=np.array(im.convert('L'))
                good=actual.shape[:2]==expected_channel.shape and np.array_equal(actual[:,:,1],expected_channel)
            else:good=actual.shape==expected.shape and np.array_equal(actual,expected)
            rows.append({'material':name,'slot':slot,'source':source.relative_to(ROOT).as_posix(),'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'decoded_pixel_equal_consumed_channels':bool(good),'comparison':'G versus source luminance' if slot=='metallicRoughnessTexture' else 'RGB exact'})
            if not good:errors.append('Consumed pixels differ '+name+'/'+slot)
    curb=mats[names['Curb pale concrete']]['pbrMetallicRoughness']
    if not np.allclose(curb.get('baseColorFactor',[]),[.35,.35,.35,1],atol=1e-6) or curb.get('metallicFactor',1)!=0 or abs(curb.get('roughnessFactor',1)-.9)>1e-6:errors.append('Wrong analytical curb factors')
    normal_rows=[];seen=set();material_corners=0
    def visit(i,parent):
        nonlocal material_corners
        if i in seen:raise ValueError('Repeated scene node')
        seen.add(i);node=a.doc['nodes'][i];matrix=parent@shared.local_matrix(node)
        if np.linalg.det(matrix[:3,:3])<=0:raise ValueError('Reflected/singular transform')
        if 'mesh' in node:
            for prim in a.doc['meshes'][node['mesh']]['primitives']:
                at=prim['attributes'];p=np.asarray(a.accessor(at['POSITION'])[1],float)@matrix[:3,:3].T+matrix[:3,3]
                n=np.asarray(a.accessor(at['NORMAL'])[1],float)@np.linalg.inv(matrix[:3,:3]);length=np.linalg.norm(n,axis=1)
                if np.any(abs(length-1)>1e-5):errors.append('Original NORMAL magnitude differs')
                n/=length[:,None];ids=np.asarray(a.accessor(prim['indices'])[1],int).reshape(-1,3);f=p[ids]
                face=np.cross(f[:,1]-f[:,0],f[:,2]-f[:,0]);face/=np.linalg.norm(face,axis=1)[:,None];align=np.einsum('ij,ikj->ik',face,n[ids]);good=bool(np.all(align>.9999));normal_rows.append({'corners':int(align.size),'min_dot':float(align.min()),'passed':good})
                if not good:errors.append('Normals versus transformed winding failed')
                # glTF Y-up top faces. Road width selected by artist-Y = -gltfZ.
                for tri,normal in zip(f,face):
                    if normal[1]>.01:
                        y=abs(float(tri[:,2].mean()));expected='Asphalt 03' if y<3 else ('Curb pale concrete' if y<3.2 else 'Dirty concrete')
                    elif normal[1]<-.01:expected='Asphalt 03'
                    else:expected='Curb pale concrete'
                    if prim['material']!=names[expected]:errors.append('Wrong surface material '+expected)
                    material_corners+=3
        for child in node.get('children',[]):visit(child,matrix)
    for i in a.doc['scenes'][a.doc.get('scene',0)]['nodes']:visit(i,np.eye(4))
    precision=load('curb_precision',ROOT/'ferramentas/portable_fuel_container/build.py').inspect(path)['tangent_audit']
    if precision['bad_length_or_orthogonality_corners'] or precision['bad_tangent_direction_corners'] or precision['bad_handedness_corners']:errors.append('Tangent frame precision failed')
    r.update({'texture_slot_pixels':rows,'transformed_normals':normal_rows,'material_corners_checked':material_corners,'tangent_precision':precision,'additional_errors':r['additional_errors']+errors,'limitations':['Slots and consumed channels verified from current model bytes; texture licenses are local provenance declarations, not new external clearance.','Original raw and derived albedos remain separate; only six actual embedded images counted.','Geometry/appearance/native-engine/gameplay remain separate gates.']})
    r['passed']=r['passed'] and not errors;return r
if __name__=='__main__':
    r=inspect(Path(sys.argv[1]));print(json.dumps(r,allow_nan=False));sys.exit(0 if r['passed'] else 1)
