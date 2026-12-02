"""Resource-only checks; not gameplay or visual acceptance."""
import hashlib, json, math, pathlib, struct, sys, unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'ferramentas'))
from asset_preview_server import validate_glb

def values(doc,data,index):
    a=doc['accessors'][index]; v=doc['bufferViews'][a['bufferView']]
    dim={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
    fmt='<'+{5126:'f',5125:'I'}[a['componentType']]*dim
    size=struct.calcsize(fmt); start=v.get('byteOffset',0)+a.get('byteOffset',0)
    return [struct.unpack_from(fmt,data,start+i*v.get('byteStride',size)) for i in range(a['count'])]

class FabarmChecks(unittest.TestCase):
    def test_delivered_exterior_glb(self):
        p=ROOT/'assets/weapons/fabarm_stf12.glb'
        self.assertTrue(p.is_file(),'Fabarm exterior GLB has not been authored')
        raw=p.read_bytes(); n=struct.unpack_from('<I',raw,12)[0]
        doc=json.loads(raw[20:20+n]); binary=raw[28+n:]
        meta=json.loads(p.with_suffix('.asset.json').read_text(encoding='utf-8'))
        self.assertEqual(validate_glb(raw),meta['meshes'])
        self.assertEqual(hashlib.sha256(raw).hexdigest(),meta['sha256'])
        total=0; minimum_area=1
        for m in doc['meshes']:
            for prim in m['primitives']:
                pos=values(doc,binary,prim['attributes']['POSITION'])
                normals=values(doc,binary,prim['attributes']['NORMAL'])
                idx=[v[0] for v in values(doc,binary,prim['indices'])]
                self.assertEqual(len(pos),len(normals))
                self.assertTrue(all(math.isfinite(v) for p in pos+normals for v in p))
                self.assertTrue(all(0<=i<len(pos) for i in idx))
                self.assertEqual(len(idx)%3,0)
                self.assertTrue(all(abs(sum(v*v for v in normal)-1)<1e-5 for normal in normals))
                for start in range(0,len(idx),3):
                    a,b,c=[pos[i] for i in idx[start:start+3]]
                    u=[b[i]-a[i] for i in range(3)]; v=[c[i]-a[i] for i in range(3)]
                    area=sum(x*x for x in (u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]))
                    self.assertGreater(area,1e-20,m['name'])
                    minimum_area=min(minimum_area,area)
                total+=len(idx)//3
        self.assertEqual(total,meta['triangles'])
        for name,point in [('Skeletal_stock_open_frame',((235-780)/500,(240-265)/500)),('Open_trigger_guard',((659-780)/500,(240-263)/500))]:
            mesh=next(m for m in doc['meshes'] if m['name']==name)
            prim=mesh['primitives'][0]; pos=values(doc,binary,prim['attributes']['POSITION']); idx=[v[0] for v in values(doc,binary,prim['indices'])]
            def turn(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
            for i in range(0,len(idx),3):
                a,b,c=[pos[j] for j in idx[i:i+3]]
                if abs(turn(a,b,c))<1e-10:continue
                t=[turn(a,b,point),turn(b,c,point),turn(c,a,point)]
                self.assertFalse(all(x>=0 for x in t) or all(x<=0 for x in t),name+' hole blocked')
        for ref in meta['reference_images']:
            self.assertEqual(hashlib.sha256(pathlib.Path(ref['path']).read_bytes()).hexdigest(),ref['sha256'])
        self.assertFalse(meta['runtime_integrated'])
        print(json.dumps({'resource_meshes':meta['meshes'],'resource_triangles':total,'minimum_cross_squared':minimum_area,'sha256':meta['sha256']}))

if __name__=='__main__':unittest.main()
