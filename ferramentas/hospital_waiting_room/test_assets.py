"""Offline checks on the delivered GLB; no engine/browser and no scene writes."""
from pathlib import Path
import hashlib, importlib.util, json, unittest
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
MODEL=ROOT/'assets/environment_3d/hospital_waiting_room/hospital_waiting_room.glb'
spec=importlib.util.spec_from_file_location('audit',ROOT/'ferramentas/fuel_station/validate.py')
audit=importlib.util.module_from_spec(spec); spec.loader.exec_module(audit)
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
class Checks(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.meta=json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf8')); cls.audit=audit.Audit(MODEL); cls.result=cls.audit.run()
 def bounds(self,name):
  node=next(n for n in self.audit.doc['nodes'] if n.get('name')==name)
  self.assertNotIn('rotation',node); self.assertNotIn('scale',node)
  p=self.audit.doc['meshes'][node['mesh']]['primitives'][0]; pts=self.audit.accessor(p['attributes']['POSITION'])[1]; t=node.get('translation',[0,0,0])
  return [[f(q[i] for q in pts)+t[i] for i in range(3)] for f in (min,max)]
 def test_container_geometry_tangents_images(self):
  self.assertEqual(self.result['errors'],[]); self.assertEqual(self.result['warnings'],[])
  s=self.result['statistics']; self.assertEqual(s['degenerate_triangles'],0); self.assertEqual(s['meshes'],self.meta['meshes']); self.assertEqual(s['triangles'],self.meta['triangles']); self.assertGreater(s['images'],0); self.assertEqual(s['images'],s['decoded_images']); self.assertEqual(sha(MODEL),self.meta['sha256'])
  for mesh in self.audit.doc['meshes']:
   for p in mesh['primitives']: self.assertTrue({'POSITION','NORMAL','TANGENT','TEXCOORD_0'} <= p['attributes'].keys())
 def test_uv_basis(self):
  import math
  for mesh in self.audit.doc['meshes']:
   for primitive in mesh['primitives']:
    attrs=primitive['attributes']; p=self.audit.accessor(attrs['POSITION'])[1]; uv=self.audit.accessor(attrs['TEXCOORD_0'])[1]; normals=self.audit.accessor(attrs['NORMAL'])[1]; tangents=self.audit.accessor(attrs['TANGENT'])[1]; idx=[x[0] for x in self.audit.accessor(primitive['indices'])[1]]
    for i in range(0,len(idx),3):
     a,b,c=idx[i:i+3]; du=uv[b][0]-uv[a][0]; dv=uv[b][1]-uv[a][1]; eu=uv[c][0]-uv[a][0]; ev=uv[c][1]-uv[a][1]; det=du*ev-dv*eu
     self.assertGreater(abs(det),1e-12,mesh.get('name'))
     s=[((p[b][j]-p[a][j])*ev-(p[c][j]-p[a][j])*dv)/det for j in range(3)]
     t=[((p[c][j]-p[a][j])*du-(p[b][j]-p[a][j])*eu)/det for j in range(3)]
     for v in (a,b,c):
      n=normals[v]; tangent=tangents[v]; dot=sum(n[j]*s[j] for j in range(3)); projected=[s[j]-dot*n[j] for j in range(3)]; length=math.sqrt(sum(x*x for x in projected)); self.assertGreater(length,1e-9)
      self.assertGreater(sum(projected[j]*tangent[j] for j in range(3))/length,.5,mesh.get('name'))
      cross=(n[1]*tangent[2]-n[2]*tangent[1],n[2]*tangent[0]-n[0]*tangent[2],n[0]*tangent[1]-n[1]*tangent[0]); self.assertGreater(sum(cross[j]*t[j] for j in range(3))*tangent[3],0,mesh.get('name'))
 def test_pbr_originals(self):
  self.assertEqual(len(self.meta['sources']),9)
  for s in self.meta['sources']:
   p=ROOT/s['path']; self.assertEqual(sha(p),s['sha256'])
   with Image.open(p) as im: im.load()
  self.assertTrue(all('uri' not in i for i in self.audit.doc['images']))
 def test_floor_support_and_clearances(self):
  floor=self.bounds('Piso'); self.assertAlmostEqual(floor[1][1],0,places=5)
  names=[n.get('name','') for n in self.audit.doc['nodes']]
  feet=[n for n in names if '_sapata_' in n or n.startswith('mesa_pe')]
  self.assertEqual(len(feet),18)
  for n in feet: self.assertAlmostEqual(self.bounds(n)[0][1],floor[1][1],delta=.0001,msg=n)
  for tag,count in [('fileira_A',3),('fileira_B',3),('individual',1)]:
   self.assertEqual(sum(n.startswith(tag+'_assento_') for n in names),count)
   for i in range(1,count+1):
    cushion=self.bounds(tag+'_assento_'+str(i))
    for side in ('frente','tras'):
     leg=self.bounds(tag+'_pe_%d_%s'%(i,side))
     self.assertLessEqual(leg[0][1], .0001)
     self.assertGreaterEqual(leg[1][1],cushion[0][1])
     for axis in (0,2): self.assertGreater(min(leg[1][axis],cushion[1][axis])-max(leg[0][axis],cushion[0][axis]),0)
  tabletop=self.bounds('mesa_tampo')
  for n in names:
   if n.startswith('mesa_pe'):
    leg=self.bounds(n); self.assertAlmostEqual(leg[1][1],tabletop[0][1],delta=.0001)
    for axis in (0,2): self.assertGreater(min(leg[1][axis],tabletop[1][axis])-max(leg[0][axis],tabletop[0][axis]),0)
  # Measure the projected free strip between the actual upholstered seat/back envelopes.
  row_a=[self.bounds(n) for n in names if n.startswith('fileira_A_')]
  row_b=[self.bounds(n) for n in names if n.startswith('fileira_B_')]
  # glTF z is negative Mixar y: A is behind B.
  gap=min(b[0][2] for b in row_b)-max(b[1][2] for b in row_a)
  self.assertGreater(gap,1.0, f'row clear strip {gap}')
  # Full-height unobstructed route on right side, excluding the table and chair themselves.
  self.assertGreater(self.bounds('mesa_tampo')[0][0]-max(self.bounds(n)[1][0] for n in names if n.startswith('fileira_')),1.0)
  self.assertFalse(any('balcao' in n.lower() or 'monitor' in n.lower() for n in names))
 def test_builder_import_is_safe(self):
  before=sha(MODEL); spec=importlib.util.spec_from_file_location('waiting_builder',Path(__file__).with_name('build.py')); module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module); self.assertEqual(sha(MODEL),before)
if __name__=='__main__': unittest.main(verbosity=2)
