"""Focused pistol resource checks, separate from gameplay and art approval."""
import hashlib
import io
import json
import math
from pathlib import Path
import struct
import unittest

from PIL import Image

ROOT=Path(__file__).resolve().parents[1]


def glb():
    raw=(ROOT/'assets/weapons/m9_reference.glb').read_bytes()
    magic,version,size=struct.unpack_from('<III',raw)
    assert magic==0x46546C67 and version==2 and size==len(raw)
    length,kind=struct.unpack_from('<II',raw,12)
    assert kind==0x4E4F534A
    doc=json.loads(raw[20:20+length])
    offset=20+length
    length,kind=struct.unpack_from('<II',raw,offset)
    assert kind==0x004E4942
    return raw,doc,raw[offset+8:offset+8+length]


def values(doc,data,index):
    accessor=doc['accessors'][index]
    view=doc['bufferViews'][accessor['bufferView']]
    dimensions={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[accessor['type']]
    count=accessor['count']*dimensions
    offset=view.get('byteOffset',0)+accessor.get('byteOffset',0)
    fmt='f' if accessor['componentType']==5126 else 'I'
    result=struct.unpack_from('<'+fmt*count,data,offset)
    return [result[i:i+dimensions] for i in range(0,count,dimensions)]


class PistolResourceTests(unittest.TestCase):
    def test_container_geometry_indices_and_embedded_texture(self):
        raw,doc,data=glb()
        triangles=0
        for mesh in doc['meshes']:
            for prim in mesh['primitives']:
                pos=values(doc,data,prim['attributes']['POSITION'])
                norm=values(doc,data,prim['attributes']['NORMAL'])
                uv=values(doc,data,prim['attributes']['TEXCOORD_0'])
                indices=[x[0] for x in values(doc,data,prim['indices'])]
                self.assertEqual(len(pos),len(norm))
                self.assertEqual(len(pos),len(uv))
                self.assertTrue(all(math.isfinite(x) for row in pos+norm+uv for x in row))
                self.assertTrue(all(0<=i<len(pos) for i in indices))
                self.assertEqual(len(indices)%3,0)
                triangles+=len(indices)//3
        report=json.loads((ROOT/'assets/weapons/m9_reference.asset.json').read_text(encoding='utf-8'))
        self.assertEqual(triangles,report['triangles'])
        self.assertEqual(len(doc['meshes']),report['meshes'])
        self.assertEqual(hashlib.sha256(raw).hexdigest(),report['sha256'])
        for image in doc['images']:
            view=doc['bufferViews'][image['bufferView']]
            offset=view.get('byteOffset',0)
            decoded=Image.open(io.BytesIO(data[offset:offset+view['byteLength']]))
            decoded.verify()

    def test_independent_modules_and_real_guard_opening(self):
        _,doc,data=glb()
        nodes=doc['nodes']
        names={nodes[i]['name'] for i in nodes[0]['children']}
        self.assertEqual(names,{'FrameModule','SlideModule','BarrelModule','GripModule','MagazineModule','ControlsModule','SightsModule'})
        self.assertTrue(all(nodes[i].get('children') for i in nodes[0]['children']))
        node=next(n for n in nodes if n['name']=='Continuous_trigger_guard')
        prim=doc['meshes'][node['mesh']]['primitives'][0]
        positions=values(doc,data,prim['attributes']['POSITION'])
        indices=[i[0] for i in values(doc,data,prim['indices'])]
        # The centre of the guard opening must not be filled by any side triangle.
        q=(.030,.030)
        def orient(a,b,c):
            return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        for i in range(0,len(indices),3):
            a,b,c=[positions[j] for j in indices[i:i+3]]
            if abs(orient(a,b,c))<1e-10:
                continue
            turns=[orient(a,b,q),orient(b,c,q),orient(c,a,q)]
            self.assertFalse(all(t>=0 for t in turns) or all(t<=0 for t in turns),'Guard opening is visibly blocked')

    def test_slide_is_not_a_see_through_shell_along_its_axis(self):
        _,doc,data=glb()
        # Rays through the reported empty central rectangle, in arbitrary
        # model units. Do not count back-facing surfaces as visual closure.
        triangles=[]
        for mesh in doc['meshes']:
            for prim in mesh['primitives']:
                points=values(doc,data,prim['attributes']['POSITION'])
                indices=[i[0] for i in values(doc,data,prim['indices'])]
                triangles.extend([points[j] for j in indices[i:i+3]] for i in range(0,len(indices),3))
        for direction in (-1,1):
            for y in (.218,.235,.250):
                for z in (-.025,0,.025):
                    covered=False
                    for a,b,c in triangles:
                        nx=(b[1]-a[1])*(c[2]-a[2])-(b[2]-a[2])*(c[1]-a[1])
                        if nx*direction>=-1e-10:
                            continue
                        # Barycentric projection in the ray's transverse plane.
                        d=(b[2]-c[2])*(a[1]-c[1])+(c[1]-b[1])*(a[2]-c[2])
                        if abs(d)<1e-12:
                            continue
                        u=((b[2]-c[2])*(y-c[1])+(c[1]-b[1])*(z-c[2]))/d
                        v=((c[2]-a[2])*(y-c[1])+(a[1]-c[1])*(z-c[2]))/d
                        hit_x=u*a[0]+v*b[0]+(1-u-v)*c[0]
                        region=.30<hit_x<.47 if direction==-1 else -.55<hit_x<-.35
                        if u>=-1e-6 and v>=-1e-6 and u+v<=1+1e-6 and region:
                            covered=True
                            break
                    self.assertTrue(covered,f'See-through upper shell: direction={direction}, y={y}, z={z}')

    def test_preview_renders_nonblank_images_and_preserves_ak(self):
        for view in ('side','hero','reverse'):
            image=Image.open(ROOT/f'output/m9-reference/model-{view}.png').convert('RGB')
            self.assertGreater(image.width,400)
            dark=sum(1 for r,g,b in image.get_flattened_data() if max(r,g,b)<180)
            self.assertGreater(dark,image.width*image.height*.08)
            self.assertLess(dark,image.width*image.height*.60)
        self.assertLess((ROOT/'docs/main/previews/m9-reference-review.html').stat().st_size,512*1024)
        ak=json.loads((ROOT/'assets/weapons/ak47_classic.asset.json').read_text(encoding='utf-8'))
        self.assertEqual(hashlib.sha256((ROOT/'assets/weapons/ak47_classic.glb').read_bytes()).hexdigest(),ak['sha256'])


if __name__=='__main__':
    unittest.main()
