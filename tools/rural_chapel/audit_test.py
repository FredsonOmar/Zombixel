import io, json, struct, tempfile, unittest
from pathlib import Path
import numpy as np
from PIL import Image
from audit_glb import Audit
from audit_geometry import ray_hit, transform, triangles


def fixture(bad_index=False, degenerate=False, bad_handedness=False, broken_image=False):
    arrays=[np.array([[0,0,0],[1,0,0],[0,1,0]],'<f4'),np.array([[0,0,1]]*3,'<f4'),np.array([[0,0],[1,0],[0,1]],'<f4'),np.array([[1,0,0,-1 if bad_handedness else 1]]*3,'<f4'),np.array([0,1,3 if bad_index else (1 if degenerate else 2)],'<u2')]
    data=bytearray(); views=[]; access=[]
    for i,a in enumerate(arrays):
        while len(data)%4: data.append(0)
        views.append({'buffer':0,'byteOffset':len(data),'byteLength':a.nbytes}); data.extend(a.tobytes())
        access.append({'bufferView':i,'componentType':5123 if i==4 else 5126,'count':len(a),'type':['VEC3','VEC3','VEC2','VEC4','SCALAR'][i]})
    b=io.BytesIO(); Image.new('RGB',(2,2),(30,60,90)).save(b,format='PNG'); img=b.getvalue(); img=img[:25] if broken_image else img
    while len(data)%4: data.append(0)
    views.append({'buffer':0,'byteOffset':len(data),'byteLength':len(img)}); data.extend(img)
    doc={'asset':{'version':'2.0'},'buffers':[{'byteLength':len(data)}],'bufferViews':views,'accessors':access,'images':[{'bufferView':5,'mimeType':'image/png'}],'meshes':[{'primitives':[{'attributes':{'POSITION':0,'NORMAL':1,'TEXCOORD_0':2,'TANGENT':3},'indices':4}]}]}
    j=json.dumps(doc,separators=(',',':')).encode(); j+=b' '*((-len(j))%4); data+=b'\0'*((-len(data))%4)
    return struct.pack('<4sII',b'glTF',2,12+8+len(j)+8+len(data))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(data),b'BIN\0')+data

class TestAudit(unittest.TestCase):
    def audit(self, **kw):
        with tempfile.TemporaryDirectory(prefix='audit-chapel-') as d:
            path=Path(d)/'fixture.glb'; path.write_bytes(fixture(**kw)); return Audit(path).run()
    def test_valid(self):
        r=self.audit(); self.assertEqual(r['status'],'PASS_TECHNICAL_ONLY',r['errors']); self.assertEqual(r['stats']['totals']['tangent_samples'],3); self.assertEqual(len(r['stats']['images']),1)
    def test_invalid_index(self): self.assertTrue(any('indices out of bounds' in x for x in self.audit(bad_index=True)['errors']))
    def test_degenerate(self): self.assertTrue(any('degenerate triangles' in x for x in self.audit(degenerate=True)['errors']))
    def test_handedness(self): self.assertTrue(any('handedness' in x for x in self.audit(bad_handedness=True)['errors']))
    def test_truncated_image(self): self.assertTrue(any('image 0' in x for x in self.audit(broken_image=True)['errors']))
    def test_truncated_container(self):
        with tempfile.TemporaryDirectory(prefix='audit-chapel-') as d:
            p=Path(d)/'broken.glb'; p.write_bytes(fixture()[:-1]); self.assertEqual(Audit(p).run()['status'],'FAIL')
    def test_ray_and_transform(self):
        triangle=np.array([[[0,0,0],[1,0,0],[0,1,0]]],float)
        self.assertAlmostEqual(ray_hit(triangle,[.2,.2,2],[0,0,-5],3),2)
        self.assertIsNone(ray_hit(triangle,[2,2,2],[0,0,-1],3))
        self.assertIsNone(ray_hit(triangle,[.2,.2,2],[0,0,-1],1))
        m=transform({'translation':[2,3,4],'scale':[2,2,2]})
        np.testing.assert_allclose(m@np.array([1,0,0,1]),[4,3,4,1])
    def test_scene_world_transforms(self):
        with tempfile.TemporaryDirectory(prefix='audit-chapel-') as d:
            p=Path(d)/'f.glb'; p.write_bytes(fixture()); a=Audit(p); a.parse()
            a.doc['nodes']=[{'translation':[2,3,4],'children':[1]}, {'mesh':0,'name':'surface','translation':[1,0,0]}]
            a.doc['scenes']=[{'nodes':[0]}]; parts=triangles(a)
            self.assertEqual(parts[0][0],'surface'); self.assertAlmostEqual(ray_hit(parts[0][1],[3.2,3.2,6],[0,0,-1],3),2)
if __name__=='__main__': unittest.main()
