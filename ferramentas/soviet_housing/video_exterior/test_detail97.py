"""Independent97 exported frontdetail, finish bindings and exact preservation."""
from pathlib import Path
from collections import Counter
import copy,hashlib,io,json,runpy,sys,unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/panel-detail97';RED='--baseline' in sys.argv
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:prior=runpy.run_path(str(Path(__file__).with_name('test_panel96.py')),run_name='detail97helpers')
finally:sys.argv=saved
h=prior['h'];arr=prior['arr'];ids=prior['ids'];tri=prior['tri'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def rows(obj,mesh):
    result=Counter()
    for p in mesh['primitives']:
        role=obj.doc['materials'][p['material']]['name'];role=role.replace('panel97_brown_front_finish','panel96_brown').replace('panel97_plate_front_finish','panel96_plate').replace('panel97_paper_front_finish','panel96_paper')
        keys=sorted(k for k in p['attributes'] if k!='TEXCOORD_1');attrs={k:arr(obj,p,k) for k in keys}
        for f in ids(obj,p):result[(role,tuple(tuple((k,tuple(attrs[k][i])) for k in keys) for i in f))]+=1
    return result


class Detail97(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=json.loads((OUT/'claim.json').read_text());cls.items=[]
        for row in cls.c['source_models']:
            old=h.Audit(Path(row['path']));new=h.Audit(Path(row['path']) if RED else OUT/'candidate'/row['case']/Path(row['path']).name)
            for obj in (old,new):
                report=obj.run()
                if report['errors']:raise AssertionError(report['errors'])
            cls.items.append((old,new))

    def test_front_geometry_details_and_chamfers(self):
        frames=('lower_plate_edge','paper_retainer','meter_bezel','meter_case_edge');expected={name+'_'+side for name in frames for side in ('left','right','top','bottom')}|{'lower_plate_vertical_joint','visible_fastener0','visible_fastener1','visible_fastener2','indicator_rim','meter_upper_mark0','meter_upper_mark1'}
        for old,new in self.items:
            detail={m['name'][16:]:m for m in new.doc['meshes'] if m['name'].startswith('primary_panel97_')};self.assertEqual(set(detail),expected);self.assertEqual(len(detail),23)
            for m in detail.values():
                t=np.concatenate([tri(new,p) for p in m['primitives']]);self.assertTrue((t>np.float32((5.35,1.49,4.49))).all());self.assertTrue((t<np.float32((6.01,2.59,4.79))).all())
                edges=Counter(tuple(sorted((tuple(a),tuple(b)))) for f in t for a,b in zip(f,np.roll(f,-1,axis=0)));self.assertEqual(set(edges.values()),{2})
                for p in m['primitives']:
                    t=tri(new,p);n=arr(new,p,'NORMAL')[ids(new,p)];cross=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);self.assertTrue((np.einsum('ij,ikj->ik',cross,n)>0).all())
            centers=((5.421,2.175,4.754,.004),(5.555,2.208,4.762,.0035),(5.684,1.778,4.742,.0025))
            for j,(x,y,z,radius) in enumerate(centers):
                vs=np.concatenate([tri(new,p).reshape(-1,3) for p in detail['visible_fastener%d'%j]['primitives']]);np.testing.assert_allclose(vs.min(axis=0),(x-radius,y-radius,z),rtol=0,atol=5e-7);np.testing.assert_allclose(vs.max(axis=0),(x+radius,y+radius,z+.0024),rtol=0,atol=5e-7)
            for r in range(4):
                for c in range(3):
                    name='primary_panel96_key%d%d'%(r,c);om=next(m for m in old.doc['meshes'] if m['name']==name);nm=next(m for m in new.doc['meshes'] if m['name']==name)
                    before=np.concatenate([tri(old,p) for p in om['primitives']]);after=np.concatenate([tri(new,p) for p in nm['primitives']]);self.assertEqual(len(after),44);np.testing.assert_array_equal(after.min(axis=(0,1)),before.min(axis=(0,1)));np.testing.assert_array_equal(after.max(axis=(0,1)),before.max(axis=(0,1)))
            for g in range(8):
                mesh=next(m for m in new.doc['meshes'] if m['name']=='primary_panel96_paper_line%02d'%g);t=np.concatenate([tri(new,p) for p in mesh['primitives']]);self.assertEqual(len(t),36);self.assertGreater(float(t[:,:,0].min()),5.42);self.assertLess(float(t[:,:,0].max()),5.58);self.assertGreater(float(t[:,:,1].min()),1.92);self.assertLess(float(t[:,:,1].max()),2.12)

    def test_preserve_layout_unchanged_attributes_and_every_noncabinet_primitive(self):
        changed={'primary_panel96_key%d%d'%(r,c) for r in range(4) for c in range(3)}|{'primary_panel96_paper_line%02d'%g for g in range(8)}|{'primary_panel96_dark_middle_module','primary_panel96_lower_small_indicator'}
        for old,new in self.items:
            self.assertEqual(set(new.doc['nodes'][0]['extras']['panel_detail97']['replaced_meshes']),changed)
            for i,m in enumerate(old.doc['meshes']):
                n=new.doc['meshes'][i];self.assertEqual(n['name'],m['name'])
                if not m['name'].startswith('primary_panel96_'):self.assertEqual(n,m)
                elif m['name'] not in changed:self.assertEqual(rows(new,n),rows(old,m))
            self.assertEqual(len(new.doc['meshes'])-len(old.doc['meshes']),23)
            norm=copy.deepcopy(new.doc)
            for key in ('nodes','meshes','materials','bufferViews','accessors','buffers','images','textures','samplers'):norm[key]=copy.deepcopy(old.doc[key])
            self.assertEqual(norm,old.doc)
            nodes=copy.deepcopy(new.doc['nodes'][:len(old.doc['nodes'])]);nodes[0]['children']=nodes[0]['children'][:len(old.doc['nodes'][0]['children'])];nodes[0]['extras'].pop('panel_detail97')
            for i,n in enumerate(old.doc['nodes']):
                if n.get('mesh') is not None and old.doc['meshes'][n['mesh']]['name'] in changed:nodes[i]=copy.deepcopy(n)
            self.assertEqual(nodes,old.doc['nodes'])
            self.assertTrue(h.audit_tangent_basis(new)['passed']);self.assertEqual(new.stats['degenerate_triangles'],0)

    def test_finish_bindings_decoded_images_and_old_resources(self):
        for old,new in self.items:
            self.assertEqual(len(new.doc['images']),40);self.assertEqual(new.doc['images'][:35],old.doc['images']);self.assertEqual(new.doc['materials'][:len(old.doc['materials'])],old.doc['materials']);self.assertEqual(len(new.doc['materials'])-len(old.doc['materials']),4)
            for image in old.doc['images']:self.assertEqual(bytes(new.view(image['bufferView'])[0]),bytes(old.view(image['bufferView'])[0]))
            for image in new.doc['images'][35:]:
                with Image.open(io.BytesIO(bytes(new.view(image['bufferView'])[0]))) as im:
                    im.load();self.assertEqual(im.size,(1024,1024));a=np.asarray(im);self.assertEqual(a.shape,(1024,1024,3))
                    if 'roughness' in image['name']:self.assertTrue((a[:,:,0]==255).all());self.assertTrue((a[:,:,2]==255).all());self.assertGreater(float(np.mean(a[:,:,1])),195)
                    else:self.assertGreater(float(a.std()),2)
            frontcount=0
            for mesh in new.doc['meshes']:
                for p in mesh['primitives']:
                    role=new.doc['materials'][p['material']]['name']
                    if not role.startswith(('panel97_brown_front','panel97_plate_front','panel97_paper_front')):continue
                    self.assertTrue(mesh['name'].startswith(('primary_panel96_','primary_panel97_')));self.assertTrue((arr(new,p,'NORMAL')[ids(new,p)][:,:,2]>.99999).all());self.assertIn('TEXCOORD_1',p['attributes'])
                    pos=arr(new,p,'POSITION');uv=arr(new,p,'TEXCOORD_1');np.testing.assert_allclose(uv[:,0],(pos[:,0]-5.36)/.64,rtol=0,atol=1e-6);np.testing.assert_allclose(uv[:,1],(2.58-pos[:,1])/1.08,rtol=0,atol=1e-6)
                    pbr=new.doc['materials'][p['material']]['pbrMetallicRoughness'];self.assertEqual(pbr['baseColorTexture']['texCoord'],1);self.assertEqual(pbr['baseColorFactor'],[1,1,1,1]);frontcount+=len(ids(new,p))
            self.assertGreater(frontcount,80);self.assertEqual(frontcount,new.doc['nodes'][0]['extras']['panel_detail97']['textured_front_triangles'])
            def binary(obj):
                b=obj.path.read_bytes();n=int.from_bytes(b[12:16],'little');return b[28+n:]
            self.assertEqual(binary(new)[:len(binary(old))],binary(old))

    def test_protected_models_scope_locks_reference_STOP(self):
        for row in self.c['source_models']:self.assertEqual(sha(row['path']),row['sha256'])
        for key in ('reference','previous_delivery','previous_board','top_approval','door_closure','canonical_receipt'):self.assertEqual(sha(self.c[key]),self.c[key+'_sha256'])
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),self.c['STOP_sha256'])
        for p,digest in json.loads(Path(self.c['previous_delivery']).read_text())['sources'].items():self.assertEqual(sha(p),digest)
        canonical=json.loads(Path(self.c['canonical_receipt']).read_text());self.assertEqual(len(canonical['protected_models']),14)
        for p,digest in canonical['protected_models'].items():self.assertEqual(sha(p),digest)
        for row in canonical['records']:self.assertEqual(sha(row['model']),row['model_sha256'])


if __name__=='__main__':
    suite=unittest.TestSuite([Detail97('test_front_geometry_details_and_chamfers')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(Detail97)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
