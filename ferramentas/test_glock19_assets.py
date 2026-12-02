"""Resource-only checks for the manually authored G19, not gameplay proof."""
import hashlib
import io
import json
import math
from pathlib import Path
import struct
import unittest
from PIL import Image
from test_m9_assets import values
from asset_preview_server import validate_glb

ROOT=Path(__file__).resolve().parents[1]


def load():
    raw=(ROOT/'assets/weapons/glock19_gen5.glb').read_bytes()
    length=struct.unpack_from('<I',raw,12)[0]
    doc=json.loads(raw[20:20+length])
    binary=raw[28+length:]
    return raw,doc,binary


class G19ResourceTests(unittest.TestCase):
    def test_integrity_indices_normals_and_textures(self):
        raw,doc,data=load()
        meta=json.loads((ROOT/'assets/weapons/glock19_gen5.asset.json').read_text(encoding='utf-8'))
        self.assertEqual(validate_glb(raw),meta['meshes'])
        self.assertEqual(hashlib.sha256(raw).hexdigest(),meta['sha256'])
        triangles=0
        for mesh in doc['meshes']:
            for prim in mesh['primitives']:
                pos=values(doc,data,prim['attributes']['POSITION'])
                normals=values(doc,data,prim['attributes']['NORMAL'])
                uv=values(doc,data,prim['attributes']['TEXCOORD_0'])
                indices=[v[0] for v in values(doc,data,prim['indices'])]
                self.assertEqual(len(pos),len(normals))
                self.assertEqual(len(pos),len(uv))
                self.assertTrue(all(math.isfinite(x) for row in pos+normals+uv for x in row))
                self.assertTrue(all(0<=i<len(pos) for i in indices))
                self.assertEqual(len(indices)%3,0)
                triangles+=len(indices)//3
        self.assertEqual(triangles,meta['triangles'])
        self.assertEqual(len(doc['images']),2)
        for image in doc['images']:
            view=doc['bufferViews'][image['bufferView']]
            off=view['byteOffset']
            with Image.open(io.BytesIO(data[off:off+view['byteLength']])) as im:im.verify()

    def test_modules_and_outward_grip_normals(self):
        _,doc,data=load()
        self.assertEqual({doc['nodes'][i]['name'] for i in doc['nodes'][0]['children']},
                         {v+'Module' for v in ('Frame','Slide','Grip','Magazine','Controls','Sights','Muzzle')})
        mesh=next(m for m in doc['meshes'] if m['name']=='Rounded_stippled_grip')
        p=mesh['primitives'][0]
        pos=values(doc,data,p['attributes']['POSITION'])
        normals=values(doc,data,p['attributes']['NORMAL'])
        side=[(v,n) for v,n in zip(pos,normals) if abs(v[2])>.083 and -.32<v[1]<-.07]
        self.assertGreater(len(side),50)
        self.assertTrue(all(v[2]*n[2]>0 for v,n in side))

    def test_guard_is_open(self):
        _,doc,data=load()
        mesh=next(m for m in doc['meshes'] if m['name']=='Open_trigger_guard')
        p=mesh['primitives'][0]
        pos=values(doc,data,p['attributes']['POSITION'])
        idx=[v[0] for v in values(doc,data,p['indices'])]
        def turn(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        for i in range(0,len(idx),3):
            a,b,c=[pos[j] for j in idx[i:i+3]]
            if abs(turn(a,b,c))<1e-10:continue
            t=[turn(a,b,(-.08,.005)),turn(b,c,(-.08,.005)),turn(c,a,(-.08,.005))]
            self.assertFalse(all(x>=0 for x in t) or all(x<=0 for x in t))

    def test_original_references_preserved(self):
        meta=json.loads((ROOT/'assets/weapons/glock19_gen5.asset.json').read_text(encoding='utf-8'))
        for ref in meta['reference_images']:
            self.assertEqual(hashlib.sha256(Path(ref['path']).read_bytes()).hexdigest(),ref['sha256'])
        self.assertFalse(meta['runtime_integrated'])
        self.assertEqual(meta['status'],'awaiting_visual_approval')


if __name__=='__main__':unittest.main()
