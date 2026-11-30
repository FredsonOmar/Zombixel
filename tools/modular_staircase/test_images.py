"""Decode all GLB embedded images and verify metadata/source hashes."""
import io,json,struct,hashlib
from pathlib import Path
from PIL import Image
R=Path(__file__).resolve().parents[2]; p=R/'assets/environment_3d/modular_staircase/escadaria_modular.glb'; raw=p.read_bytes(); jlen=struct.unpack_from('<I',raw,12)[0]; doc=json.loads(raw[20:20+jlen]); off=20+jlen; length,kind=struct.unpack_from('<I4s',raw,off); assert kind==b'BIN\0'; binary=raw[off+8:off+8+length]
meta=json.loads(p.with_suffix('.asset.json').read_text(encoding='utf8')); assert hashlib.sha256(raw).hexdigest()==meta['sha256']
for src in meta['sources']: assert hashlib.sha256((R/src['path']).read_bytes()).hexdigest()==src['sha256']
for im in doc['images']:
 v=doc['bufferViews'][im['bufferView']]; image=Image.open(io.BytesIO(binary[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']])); image.load(); assert image.width>0 and image.height>0; print('DECODE',image.format,image.size)
assert len(doc['images'])==3
print('PASS 3 embedded images fully decoded; GLB and 3 source hashes match')
