"""Malformed model regression fixtures (not replacement production models)."""
import json
from pathlib import Path
import struct
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
import asset_preview_server as preview


def glb_document():
    return {'asset':{'version':'2.0'},'scene':0,'scenes':[{'nodes':[0]}],
            'nodes':[{'mesh':0}], 'meshes':[{'primitives':[{'attributes':{'POSITION':0}}]}],
            'buffers':[{'byteLength':36}], 'bufferViews':[{'buffer':0,'byteLength':36}],
            'accessors':[{'bufferView':0,'componentType':5126,'count':3,'type':'VEC3'}]}


def glb(document):
    payload=json.dumps(document,separators=(',',':')).encode()
    payload+=b' '*((-len(payload))%4)
    binary=struct.pack('<9f',0,0,0,1,0,0,0,1,0)
    return struct.pack('<4sII',b'glTF',2,28+len(payload)+len(binary))+struct.pack('<II',len(payload),0x4e4f534a)+payload+struct.pack('<II',len(binary),0x004e4942)+binary


class ModelValidationTests(unittest.TestCase):
    def test_valid_fixture_and_truncated_glb(self):
        data=glb(glb_document())
        self.assertEqual(preview.validate_glb(data),1)
        with self.assertRaises(ValueError): preview.validate_glb(data[:-4])

    def test_accessor_cannot_read_beyond_buffer_view(self):
        document=glb_document(); document['accessors'][0]['byteOffset']=24
        with self.assertRaisesRegex(ValueError,'[Aa]ccessor'):
            preview.validate_glb(glb(document))

    def test_scene_must_reference_existing_nodes(self):
        document=glb_document(); document['scenes'][0]['nodes']=[99]
        with self.assertRaisesRegex(ValueError,'[Cc]ena|[Ss]cene|[Nn]ode'):
            preview.validate_glb(glb(document))

    def test_external_texture_is_rejected(self):
        document=glb_document(); document['images']=[{'uri':'texture.png'}]
        with self.assertRaisesRegex(ValueError,'externa'): preview.validate_glb(glb(document))

if __name__=='__main__': unittest.main(verbosity=2)
