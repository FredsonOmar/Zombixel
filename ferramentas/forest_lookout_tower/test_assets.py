"""Self-contained positive and negative GLB resource controls; no builder required."""
import copy
import io
import json
from pathlib import Path
import struct
import unittest
from unittest.mock import patch
import importlib.util
from PIL import Image

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('tower_validate',ROOT/'ferramentas/forest_lookout_tower/validate.py')
v=importlib.util.module_from_spec(spec); spec.loader.exec_module(v)


def fixture():
    data=bytearray(); views=[]; accessors=[]
    def add(fmt, rows, typ, component):
        while len(data)%4: data.append(0)
        start=len(data)
        for row in rows: data.extend(struct.pack('<'+fmt,*row))
        views.append({'buffer':0,'byteOffset':start,'byteLength':len(data)-start})
        accessors.append({'bufferView':len(views)-1,'componentType':component,'count':len(rows),'type':typ})
        return len(accessors)-1
    p=add('3f',[(0,0,0),(1,0,0),(0,1,0)],'VEC3',5126)
    n=add('3f',[(0,0,1)]*3,'VEC3',5126)
    t=add('4f',[(1,0,0,1)]*3,'VEC4',5126)
    uv=add('2f',[(0,0),(1,0),(0,1)],'VEC2',5126)
    ix=add('H',[(0,),(1,),(2,)],'SCALAR',5123)
    out=io.BytesIO(); Image.new('RGB',(2,2),'red').save(out,format='PNG'); payload=out.getvalue()
    while len(data)%4: data.append(0)
    views.append({'buffer':0,'byteOffset':len(data),'byteLength':len(payload)}); data.extend(payload)
    doc={'asset':{'version':'2.0'},'buffers':[{'byteLength':len(data)}],'bufferViews':views,'accessors':accessors,
         'images':[{'bufferView':len(views)-1,'mimeType':'image/png'}], 'textures':[{'source':0}],
         'materials':[{'pbrMetallicRoughness':{'baseColorTexture':{'index':0}}}],
         'meshes':[{'primitives':[{'attributes':{'POSITION':p,'NORMAL':n,'TANGENT':t,'TEXCOORD_0':uv},'indices':ix,'material':0}]}],
         'nodes':[{'mesh':0}],'scenes':[{'nodes':[0]}],'scene':0}
    return doc,data


def pack(doc,data):
    js=json.dumps(doc,allow_nan=True,separators=(',',':')).encode(); js+=b' '*((-len(js))%4)
    binary=bytes(data)+b'\0'*((-len(data))%4)
    return struct.pack('<4sII',b'glTF',2,12+8+len(js)+8+len(binary))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(binary),b'BIN\0')+binary


class ResourceTests(unittest.TestCase):
    def setUp(self): self.doc,self.data=fixture()
    def run_audit(self):
        with patch.object(Path,'read_bytes',return_value=pack(self.doc,self.data)):
            return v.check('fixture.glb')
    def reject(self, message):
        with self.assertRaisesRegex(Exception,message): self.run_audit()
    def offset(self, accessor): return self.doc['bufferViews'][self.doc['accessors'][accessor]['bufferView']]['byteOffset']
    def test_valid(self):
        result=self.run_audit(); self.assertEqual(result['status'],'pass'); self.assertEqual(result['tangent_audit']['checked_corners'],3); self.assertEqual(len(result['images']),1)
    def test_out_of_range_index(self):
        struct.pack_into('<H',self.data,self.offset(4)+4,3); self.reject('indices')
    def test_signed_index(self):
        self.doc['accessors'][4]['componentType']=5122; self.reject('index accessor')
    def test_nonfinite(self):
        struct.pack_into('<f',self.data,self.offset(0),float('nan')); self.reject('nonfinite')
    def test_corrupt_image(self):
        self.data[self.doc['bufferViews'][5]['byteOffset']]=0; self.reject('image|identify')
    def test_external_image(self):
        self.doc['images'][0]={'uri':'texture.png'}; self.reject('embedded')
    def test_uv_degenerate(self):
        off=self.offset(3); self.data[off:off+24]=bytes(24); self.reject('derivative')
    def test_wrong_handedness(self):
        off=self.offset(2)
        for i in range(3): struct.pack_into('<f',self.data,off+16*i+12,-1)
        self.reject('derivative')
    def test_invalid_w(self):
        struct.pack_into('<f',self.data,self.offset(2)+12,0); self.reject('tangent W')
    def test_view_overflow(self):
        self.doc['bufferViews'][0]['byteLength']=len(self.data)+1; self.reject('exceeds')
    def test_bad_texture_reference(self):
        self.doc['textures'][0]['source']=-1; self.reject('texture source')
    def test_scene_cycle(self):
        self.doc['nodes'][0]['children']=[0]; self.reject('cycle')
    def test_analytic_without_uv_or_tangent(self):
        self.doc['materials'][0]={'pbrMetallicRoughness':{'metallicFactor':0.2}}
        attrs=self.doc['meshes'][0]['primitives'][0]['attributes']
        del attrs['TANGENT']; del attrs['TEXCOORD_0']
        result=self.run_audit()
        self.assertEqual(result['tangent_audit']['analytic_primitives_without_basis'],1)
        self.assertEqual(result['tangent_audit']['checked_corners'],0)
    def test_analytic_with_wrong_handedness(self):
        self.doc['materials'][0]={}
        for i in range(3): struct.pack_into('<f',self.data,self.offset(2)+16*i+12,-1)
        self.reject('derivative')
    def test_textured_missing_basis(self):
        del self.doc['meshes'][0]['primitives'][0]['attributes']['TANGENT']
        self.reject('requires tangent')
    def test_other_uv_channel_rejected(self):
        self.doc['materials'][0]['pbrMetallicRoughness']['baseColorTexture']['texCoord']=1
        self.reject('TEXCOORD_0')

if __name__=='__main__': unittest.main(verbosity=2)
