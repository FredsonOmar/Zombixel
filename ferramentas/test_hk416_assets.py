"""Focused resource checks; no Godot, gameplay or full-regression claim."""
from __future__ import annotations
import hashlib,json,math,struct,unittest
from pathlib import Path
from asset_preview_server import validate_glb
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output/hk416-reference'

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def unpack(raw):
    n=struct.unpack_from('<I',raw,12)[0]
    return json.loads(raw[20:20+n]),raw[28+n:]

def accessor(doc,data,index):
    a=doc['accessors'][index];v=doc['bufferViews'][a['bufferView']]
    dims={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
    fmt='<'+{5126:'f',5125:'I',5123:'H',5121:'B'}[a['componentType']]*dims
    size=struct.calcsize(fmt);off=v.get('byteOffset',0)+a.get('byteOffset',0)
    stride=v.get('byteStride',size)
    assert off+(a['count']-1)*stride+size<=v.get('byteOffset',0)+v['byteLength']
    return [struct.unpack_from(fmt,data,off+i*stride) for i in range(a['count'])]

class HK416ResourceChecks(unittest.TestCase):
    def test_actual_reference_asset(self):
        path=ROOT/'assets/weapons/hk416_a5.glb'
        self.assertTrue(path.exists(),'Missing authored HK416 A5 GLB')
        raw=path.read_bytes();doc,data=unpack(raw)
        count=validate_glb(raw)
        self.assertEqual(count,len(doc['meshes']))
        meta=json.loads(path.with_suffix('.asset.json').read_text(encoding='utf-8'))
        self.assertEqual(meta['sha256'],digest(path))
        self.assertEqual(meta['reference_variant'],'Pictured A5 11in; gameplay variant undecided')
        groups={n['name'] for n in doc['nodes'] if 'mesh' not in n}
        for name in ('Stock','Receiver','Handguard','Magazine','Grip','TriggerGuard','BarrelExterior','Sights','Controls'):
            self.assertIn(name+'Module',groups)
        triangles=vertices=0;minimum=math.inf;guard=[];allpos=[];alltris=[]
        for mesh in doc['meshes']:
            for p in mesh['primitives']:
                pos=accessor(doc,data,p['attributes']['POSITION']);norm=accessor(doc,data,p['attributes']['NORMAL'])
                ids=[x[0] for x in accessor(doc,data,p['indices'])]
                self.assertEqual(len(pos),len(norm));self.assertEqual(len(ids)%3,0)
                self.assertGreater(len(ids),0);self.assertLess(max(ids),len(pos));self.assertGreaterEqual(min(ids),0)
                self.assertTrue(all(math.isfinite(v) for pt in pos+norm for v in pt))
                for normal in norm:self.assertAlmostEqual(math.sqrt(sum(v*v for v in normal)),1,places=4)
                for k in range(0,len(ids),3):
                    a,b,c=[pos[q] for q in ids[k:k+3]]
                    u=[b[i]-a[i] for i in range(3)];v=[c[i]-a[i] for i in range(3)]
                    cross=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
                    area=math.sqrt(sum(q*q for q in cross))*.5
                    self.assertGreater(area,1e-13,f'Degenerate triangle: {mesh["name"]} #{k//3}')
                    minimum=min(minimum,area)
                    alltris.append((a,b,c))
                    if mesh['name']=='Open_trigger_guard':guard.append((a,b,c))
                triangles+=len(ids)//3;vertices+=len(pos);allpos.extend(pos)
        self.assertEqual(triangles,meta['triangles']);self.assertEqual(count,meta['meshes'])
        # A ray normal to reference plane must cross neither guard side nor fill.
        self.assertGreater(len(guard),0)
        def hits(px,py,faces=guard):
            for a,b,c in faces:
                den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
                if abs(den)<1e-12:continue
                u=((b[1]-c[1])*(px-c[0])+(c[0]-b[0])*(py-c[1]))/den
                v=((c[1]-a[1])*(px-c[0])+(a[0]-c[0])*(py-c[1]))/den
                if min(u,v,1-u-v)>1e-6:return True
            return False
        for x,y in ((713,265),(723,278),(760,265)):
            self.assertFalse(hits((x-635)/500,(250-y)/500),'Guard opening blocked')
        for x,y in ((700,174),(800,175),(72,149)):
            self.assertTrue(hits((x-635)/500,(250-y)/500,alltris),'Unexpected detached exterior seam')
        self.assertFalse(hits((1150-635)/500,(250-201)/500,alltris),'Stock sling slot occluded')
        baseline=json.loads((OUT/'preservation-baseline.json').read_text(encoding='utf-8'))
        for item in baseline['protected_files']:
            self.assertEqual(digest(Path(item['path'])),item['sha256'],item['path'])
        for item in meta['reference_images']:
            self.assertEqual(digest(Path(item['path'])),item['sha256'])
        for item in meta['dependencies']:
            self.assertEqual(digest(ROOT/item['path']),item['sha256'])
        self.assertEqual(digest(ROOT/meta['recipe']),meta['recipe_sha256'])
        report={'status':'PASS','test_kind':'resource-only','meshes':count,'triangles':triangles,'vertices':vertices,
                'minimum_triangle_area':minimum,'all_indices_in_range':True,'all_normals_finite_unit':True,
                'all_triangles_nondegenerate':True,'guard_opening_rays':3,
                'receiver_and_muzzle_seam_rays':3,'stock_sling_slot_ray_open':True,
                'reference_and_existing_files_unchanged':True,'protected_files':len(baseline['protected_files']),
                'glb_sha256':digest(path),'glb_bytes':len(raw),
                'bounds':[[min(p[i] for p in allpos) for i in range(3)],[max(p[i] for p in allpos) for i in range(3)]],
                'godot_runtime':False,'gameplay':False,'human_visual_approval':False}
        (OUT/'asset-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
        print(json.dumps(report))

if __name__=='__main__':unittest.main(verbosity=2)
