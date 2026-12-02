"""Resource assertions on the real exported patient room; no native engine invocation."""
from pathlib import Path
import hashlib
import io
import json
import math
import sys
import unittest
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
from validate import Audit
MODEL=ROOT/'assets/environment_3d/hospital_patient_room/hospital_patient_room.glb'
OUT=ROOT/'output/hospital-patient-room'

def multiply(a,b):
    return [[sum(a[i][k]*b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]

def matrix(node):
    if 'matrix' in node:return [[node['matrix'][j*4+i] for j in range(4)] for i in range(4)]
    x,y,z,w=node.get('rotation',[0,0,0,1]);s=node.get('scale',[1,1,1]);t=node.get('translation',[0,0,0])
    r=[[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
       [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
       [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]
    return [[r[i][j]*s[j] if j<3 else t[i] for j in range(4)] for i in range(3)]+[[0,0,0,1]]

def load():
    audit=Audit(MODEL);report=audit.run();assert not report['errors'],report['errors']
    meta=json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf-8'))
    bounds={};parents={}
    for i,node in enumerate(audit.doc['nodes']):
        for child in node.get('children',[]):parents[child]=i
    def world(i):
        local=matrix(audit.doc['nodes'][i]);return multiply(world(parents[i]),local) if i in parents else local
    for i,node in enumerate(audit.doc['nodes']):
        if 'mesh' not in node:continue
        points=[];transform=world(i)
        for primitive in audit.doc['meshes'][node['mesh']]['primitives']:
            for p in audit.accessor(primitive['attributes']['POSITION'])[1]:
                points.append([sum(transform[j][k]*(*p,1)[k] for k in range(4)) for j in range(3)])
        bounds[node['name']]=[[min(p[j] for p in points),max(p[j] for p in points)] for j in range(3)]
    images=[]
    for image in audit.doc.get('images',[]):
        payload=audit.view(image['bufferView'])[0]
        with Image.open(io.BytesIO(payload)) as im:
            im.load();images.append({'size':list(im.size),'format':im.format})
    return audit,report,meta,bounds,images

class PatientRoomTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.audit,cls.report,cls.meta,cls.bounds,cls.images=load()
    def test_container_inventory_and_pixel_decoding(self):
        self.assertEqual(self.report['errors'],[])
        self.assertEqual(self.report['statistics']['meshes'],self.meta['meshes'])
        self.assertEqual(self.report['statistics']['triangles'],self.meta['triangles'])
        self.assertEqual(self.report['statistics']['degenerate_triangles'],0)
        self.assertEqual(len(self.images),6)
        self.assertTrue(all(x['size']==[1024,1024] for x in self.images))
        self.assertEqual(hashlib.sha256(MODEL.read_bytes()).hexdigest(),self.meta['sha256'])
    def test_tangent_basis_and_uvs(self):
        for mesh in self.audit.doc['meshes']:
            for primitive in mesh['primitives']:
                attrs=primitive['attributes'];self.assertTrue({'POSITION','NORMAL','TANGENT','TEXCOORD_0'}<=attrs.keys())
                normals=self.audit.accessor(attrs['NORMAL'])[1];tangents=self.audit.accessor(attrs['TANGENT'])[1]
                for n,t in zip(normals,tangents):
                    self.assertLess(abs(sum(x*x for x in t[:3])-1),.002,mesh['name'])
                    self.assertLess(abs(sum(n[i]*t[i] for i in range(3))),.002,mesh['name'])
                    self.assertIn(t[3],[-1,1])
    def test_ground_contact_of_furnishings(self):
        for prefix,count in [('Rubber caster',4),('Cabinet foot',4),('Chair leg',4),('Track post foot',1)]:
            objects=[b for n,b in self.bounds.items() if n.startswith(prefix)]
            self.assertEqual(len(objects),count,prefix)
            for b in objects:self.assertAlmostEqual(b[1][0],0,places=5,msg=prefix)
    def test_window_really_has_wall_aperture(self):
        walls=[b for n,b in self.bounds.items() if n.startswith('Rear ') and 'wall protection' not in n and 'skirting' not in n]
        self.assertEqual(len(walls),4)
        # The window's central region must not intersect any structural rear wall AABB.
        for x in (-.6,.5,1.6):
            for y in (1.4,1.8,2.2):
                self.assertFalse(any(b[0][0]<x<b[0][1] and b[1][0]<y<b[1][1] for b in walls))
    def test_curtain_bed_and_groups(self):
        names=self.bounds.keys()
        self.assertEqual(sum(n.startswith('Side safety rail') for n in names),4)
        self.assertEqual(sum(n.startswith('Side rail upright') for n in names),12)
        self.assertEqual(sum(n.startswith('Curtain hanger') for n in names),9)
        curtain=next(b for n,b in self.bounds.items() if n.startswith('Partially gathered'))
        self.assertGreater(curtain[0][1]-curtain[0][0],.12)
        self.assertLess(curtain[1][1],2.5)
        self.assertEqual(set(self.meta['groups']),{'Architecture','PatientBed','BedsideCabinet','VisitorChair','PrivacyCurtain'})
    def test_source_maps_preserved(self):
        for source in self.meta['sources']:
            self.assertEqual(hashlib.sha256((ROOT/source['path']).read_bytes()).hexdigest(),source['sha256'])

if __name__=='__main__':
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(PatientRoomTest))
    if result.wasSuccessful():
        audit,report,meta,bounds,images=load()
        (OUT/'validation.json').write_text(json.dumps({'status':'passed','tests':result.testsRun,'statistics':report['statistics'],'validator_warnings':report['warnings'],'warning_resolution':'All six embedded images fully decoded with Pillow in this run; original audit warns that it checks markers only','images':images,'model_sha256':meta['sha256'],'world_bounds':bounds},indent=2),encoding='utf-8')
    raise SystemExit(0 if result.wasSuccessful() else 1)
