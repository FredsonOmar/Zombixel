#!/usr/bin/env python3
"""Independent read-only GLB audit. Run: python ferramentas/rural_chapel/audit_glb.py [path]
Report: output/rural-chapel/audit-report.json. Requires numpy and Pillow.
Geometry inventory is descriptive; it does not certify support or openings.
"""
import argparse, hashlib, io, json, math, struct, sys, traceback
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
DEFAULT = ROOT / 'assets/environment_3d/rural_chapel/capela_rural.glb'
REPORT = ROOT / 'output/rural-chapel/audit-report.json'
COMP = {5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}
WIDTH = {'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT2':4,'MAT3':9,'MAT4':16}

class Audit:
    def __init__(self, path):
        self.path=path; self.errors=[]; self.warnings=[]; self.stats={}; self.doc={}; self.bin=b''
    def check(self, condition, msg):
        if not condition: self.errors.append(msg)
        return bool(condition)
    def view(self, i):
        v=self.doc['bufferViews'][i]; assert v.get('buffer',0)==0, 'external/multiple buffers unsupported'
        start=v.get('byteOffset',0); size=v['byteLength']; assert start>=0 and size>=0 and start+size<=len(self.bin), 'bufferView out of range'
        return v, self.bin[start:start+size]
    def accessor(self, i):
        a=self.doc['accessors'][i]; typ=a['type']; n=a['count']; dt=np.dtype(COMP[a['componentType']]); w=WIDTH[typ]
        assert n>=1, 'empty accessor'; assert typ not in ('MAT2','MAT3') or dt.itemsize==4, 'padded matrix accessor unsupported'
        assert 'sparse' not in a, 'sparse accessor unsupported (not audited)'
        assert 'bufferView' in a, 'accessor without bufferView unsupported'
        v,b=self.view(a['bufferView']); off=a.get('byteOffset',0); stride=v.get('byteStride',dt.itemsize*w)
        assert off>=0 and off%dt.itemsize==0 and stride>=dt.itemsize*w and stride%dt.itemsize==0, 'invalid offset/stride'
        assert off+(n-1)*stride+dt.itemsize*w<=len(b), 'accessor outside bufferView'
        arr=np.ndarray((n,w), dtype=dt, buffer=b, offset=off, strides=(stride,dt.itemsize)).copy()
        if a.get('normalized'):
            assert dt.kind in 'iu', 'normalized float'
            info=np.iinfo(dt); arr=np.maximum(arr.astype(float)/info.max,-1)
        if arr.dtype.kind=='f': assert np.isfinite(arr).all(), 'nonfinite values'
        if 'min' in a: assert np.allclose(arr.min(axis=0),a['min'],rtol=1e-5,atol=1e-6), 'incorrect accessor min'
        if 'max' in a: assert np.allclose(arr.max(axis=0),a['max'],rtol=1e-5,atol=1e-6), 'incorrect accessor max'
        return arr
    def parse(self):
        raw=self.path.read_bytes(); self.stats.update(sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw))
        assert len(raw)>=20, 'short GLB'; magic,ver,total=struct.unpack_from('<4sII',raw)
        assert magic==b'glTF' and ver==2 and total==len(raw), 'invalid GLB header/length'
        chunks=[]; pos=12
        while pos<len(raw):
            assert pos+8<=len(raw), 'truncated chunk header'; length,kind=struct.unpack_from('<I4s',raw,pos); pos+=8
            assert length%4==0 and pos+length<=len(raw), 'invalid chunk size'; chunks.append((kind,raw[pos:pos+length])); pos+=length
        assert chunks and chunks[0][0]==b'JSON' and sum(k==b'JSON' for k,_ in chunks)==1, 'missing/duplicate JSON'
        assert len(chunks)<=2 and (len(chunks)==1 or chunks[1][0]==b'BIN\0'), 'unsupported chunks/order'
        self.doc=json.loads(chunks[0][1].decode('utf-8')); assert self.doc.get('asset',{}).get('version')=='2.0', 'not glTF 2.0'
        self.bin=chunks[1][1] if len(chunks)>1 else b''
        buffers=self.doc.get('buffers',[]); assert len(buffers)<=1, 'multiple buffers unsupported'
        if buffers:
            assert 'uri' not in buffers[0], 'external buffer unsupported'; n=buffers[0]['byteLength']; assert n<=len(self.bin)<=n+3, 'BIN length mismatch'; self.bin=self.bin[:n]
        else: assert not self.bin, 'unreferenced BIN'
        for i in range(len(self.doc.get('bufferViews',[]))): self.view(i)
        self.arrays=[]
        for i in range(len(self.doc.get('accessors',[]))):
            try: self.arrays.append(self.accessor(i))
            except Exception as e: self.errors.append(f'accessor {i}: {e}'); self.arrays.append(None)
        self.stats['accessors']=len(self.arrays)
    def images(self):
        result=[]
        for i,img in enumerate(self.doc.get('images',[])):
            try:
                assert 'bufferView' in img and 'uri' not in img, 'only embedded images supported'
                _,data=self.view(img['bufferView']); mime=img.get('mimeType'); assert mime in ('image/png','image/jpeg'), 'unsupported MIME'
                with Image.open(io.BytesIO(data)) as im:
                    assert im.format=={'image/png':'PNG','image/jpeg':'JPEG'}[mime], 'MIME mismatch'
                    im.load(); result.append({'index':i,'format':im.format,'size':list(im.size),'mode':im.mode,'sha256':hashlib.sha256(data).hexdigest()})
            except Exception as e: self.errors.append(f'image {i}: {e}')
        self.stats['images']=result
    def primitives(self):
        records=[]; totals={'triangles':0,'degenerate_geometry':0,'degenerate_uv':0,'tangent_samples':0,'tangent_direction_bad':0,'tangent_handedness_bad':0,'normal_bad':0,'tangent_bad':0}
        for mi,mesh in enumerate(self.doc.get('meshes',[])):
            for pi,p in enumerate(mesh.get('primitives',[])):
                label=f'mesh {mi} {mesh.get("name","")} primitive {pi}'
                try:
                    assert p.get('mode',4)==4, 'non-TRIANGLES primitive unsupported'; attrs=p['attributes']; pos=self.arrays[attrs['POSITION']]; assert pos is not None and pos.shape[1]==3, 'invalid POSITION'
                    for name,idx in attrs.items():
                        a=self.arrays[idx]; assert a is not None and len(a)==len(pos), f'invalid {name} accessor/count'
                    if 'indices' in p:
                        ia=self.doc['accessors'][p['indices']]; assert ia['componentType'] in (5121,5123,5125) and ia['type']=='SCALAR', 'invalid index type'; ix=self.arrays[p['indices']]; assert ix is not None; ix=ix[:,0].astype(np.int64)
                    else: ix=np.arange(len(pos))
                    assert len(ix)%3==0 and len(ix)>0 and ix.max()<len(pos), 'indices out of bounds or incomplete triangles'
                    tri=ix.reshape(-1,3); v=pos.astype(float); e1=v[tri[:,1]]-v[tri[:,0]]; e2=v[tri[:,2]]-v[tri[:,0]]; cross=np.cross(e1,e2); area=np.linalg.norm(cross,axis=1); deg=area<=1e-12
                    totals['triangles']+=len(tri); totals['degenerate_geometry']+=int(deg.sum()); self.check(not deg.any(),f'{label}: {deg.sum()} degenerate triangles')
                    assert 'NORMAL' in attrs, 'NORMAL missing'; n=self.arrays[attrs['NORMAL']].astype(float); assert n.shape[1]==3, 'NORMAL not VEC3'
                    nl=np.linalg.norm(n,axis=1); bad=np.abs(nl-1)>1e-3; totals['normal_bad']+=int(bad.sum()); self.check(not bad.any(),f'{label}: {bad.sum()} non-unit normals')
                    assert 'TEXCOORD_0' in attrs and 'TANGENT' in attrs, 'TEXCOORD_0 or TANGENT missing'; uv=self.arrays[attrs['TEXCOORD_0']].astype(float); t=self.arrays[attrs['TANGENT']].astype(float); assert uv.shape[1]==2 and t.shape[1]==4, 'wrong UV/tangent dimensions'
                    tl=np.linalg.norm(t[:,:3],axis=1); bad=(np.abs(tl-1)>1e-3)|(np.abs(np.sum(n*t[:,:3],axis=1))>1e-3)|(np.abs(np.abs(t[:,3])-1)>1e-5); totals['tangent_bad']+=int(bad.sum()); self.check(not bad.any(),f'{label}: {bad.sum()} invalid tangent frames')
                    du1=uv[tri[:,1]]-uv[tri[:,0]]; du2=uv[tri[:,2]]-uv[tri[:,0]]; det=du1[:,0]*du2[:,1]-du1[:,1]*du2[:,0]; uvbad=np.abs(det)<=1e-12; totals['degenerate_uv']+=int(uvbad.sum()); self.check(not uvbad.any(),f'{label}: {uvbad.sum()} degenerate UV triangles')
                    good=~(uvbad|deg); inds=tri[good]; d=det[good,None]; td=(e1[good]*du2[good,1,None]-e2[good]*du1[good,1,None])/d; bd=(e2[good]*du1[good,0,None]-e1[good]*du2[good,0,None])/d
                    # Compare per-corner projected UV derivatives; smooth vertex tangents may deviate.
                    nn=n[inds]; tt=t[inds,:3]; proj=td[:,None,:]-nn*np.sum(nn*td[:,None,:],axis=2)[:,:,None]; plen=np.linalg.norm(proj,axis=2); valid=plen>1e-12; dots=np.sum(tt*proj,axis=2)/np.maximum(plen,1e-30); handed=np.sum(np.cross(nn,tt)*bd[:,None,:],axis=2)*t[inds,3]; direction=valid&(dots<=0); hbad=valid&(handed<=0)
                    totals['tangent_samples']+=int(valid.sum()); totals['tangent_direction_bad']+=int(direction.sum()); totals['tangent_handedness_bad']+=int(hbad.sum()); self.check(not direction.any(),f'{label}: {direction.sum()} tangent directions oppose UV'); self.check(not hbad.any(),f'{label}: {hbad.sum()} tangent handedness mismatches UV')
                    records.append({'mesh':mi,'primitive':pi,'name':mesh.get('name',''),'vertices':len(pos),'triangles':len(tri),'local_bounds':[v.min(axis=0).tolist(),v.max(axis=0).tolist()]})
                except Exception as e: self.errors.append(f'{label}: {e}')
        self.stats['primitives']=records; self.stats['totals']=totals
        self.check(bool(records),'no auditable primitives')
    def run(self):
        try: self.parse(); self.images(); self.primitives()
        except Exception as e: self.errors.append(f'container: {type(e).__name__}: {e}')
        return {'asset':str(self.path),'status':'FAIL' if self.errors else 'PASS_TECHNICAL_ONLY','errors':self.errors,'warnings':self.warnings,'stats':self.stats,'limitations':['No scene-transformed shell, roof/gable support, bell/support, opening or step/ground tests performed; primitive bounds are local only.','No renderer, Godot, visual approval, physics or gameplay assessment.','UV tangent comparison is per triangle corner and only tests orientation/handedness, not exact MikkTSpace averaging.']}

def main():
    p=argparse.ArgumentParser(); p.add_argument('asset',nargs='?',default=str(DEFAULT)); args=p.parse_args(); result=Audit(Path(args.asset)).run(); REPORT.parent.mkdir(parents=True,exist_ok=True); REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8'); print(json.dumps(result,indent=2,ensure_ascii=False)); return 1 if result['errors'] else 0
if __name__=='__main__': sys.exit(main())
