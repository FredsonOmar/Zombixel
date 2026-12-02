"""123 resource/preservation and actual aggregate geometry tests.
Artist dimensions and finite support samples, not physical/collision certification.
"""
from pathlib import Path
from collections import Counter
import copy,hashlib,json,runpy,sys,unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment123';RED='--baseline' in sys.argv
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:helpers=runpy.run_path(str(Path(__file__).with_name('test_panel96.py')))
finally:sys.argv=saved
h=helpers['h'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def values(a,p,key):return np.asarray(a.accessor(p['attributes'][key])[1])
def binary(p):
    b=p.read_bytes();n=int.from_bytes(b[12:16],'little');return b[28+n:]


class AggregateGeometry123(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=json.loads((OUT/'claim.json').read_text());cls.items=[]
        for row in cls.c['source_models']:
            old=h.Audit(Path(row['path']));new=h.Audit(Path(row['path']) if RED else OUT/'candidate'/row['case']/Path(row['path']).name)
            for a in (old,new):assert not a.run()['errors']
            cls.items.append((row,old,new))

    def test_new_physical_shards_exist_not_only_normal_map(self):
        for row,old,new in self.items:
            self.assertEqual(len(new.doc['meshes']),len(old.doc['meshes'])+1);self.assertEqual(new.doc['meshes'][-1]['name'],'first_window_aggregate123_geometry');self.assertEqual(new.doc['meshes'][-1]['primitives'][0]['material'],76);self.assertNotIn('normalTexture',new.doc['materials'][76]);self.assertEqual(len(new.doc['images']),49)

    def test_old_model_every_mesh_material_image_attribute_exact_and_color_projection(self):
        for row,old,new in self.items:
            norm=copy.deepcopy(new.doc);norm['nodes'][0]['children'].pop();norm['nodes'][0]['extras'].pop('environment123');norm['nodes'].pop();norm['meshes'].pop();norm['materials'].pop();norm['accessors']=norm['accessors'][:-7];norm['bufferViews']=norm['bufferViews'][:-7];norm['buffers']=copy.deepcopy(old.doc['buffers']);self.assertEqual(norm,old.doc);self.assertEqual(binary(new.path)[:len(binary(old.path))],binary(old.path));self.assertEqual(new.doc['materials'][-1]['pbrMetallicRoughness'],old.doc['materials'][74]['pbrMetallicRoughness']);self.assertTrue(h.audit_tangent_basis(new)['passed']);p=new.doc['meshes'][-1]['primitives'][0];pos=values(new,p,'POSITION');uv2=values(new,p,'TEXCOORD_2');self.assertTrue(np.allclose(uv2[:,0],(pos[:,0]-6)/3,atol=2e-7,rtol=0));self.assertTrue(np.allclose(uv2[:,1],(5.95-pos[:,1])/2.7,atol=2e-7,rtol=0))

    def test_shards_closed_oriented_protruding_supported_and_pairwise_separated(self):
        for row,old,new in self.items:
            ledger=json.loads((new.path.parent/'aggregate-ledger.json').read_text());self.assertEqual(ledger['model_sha256'],sha(new.path));self.assertEqual(len(ledger['fragments']),4200);p=new.doc['meshes'][-1]['primitives'][0];pos=values(new,p,'POSITION');normal=values(new,p,'NORMAL');ids=np.asarray(new.accessor(p['indices'])[1]).reshape(-1,3);tri=pos[ids];self.assertEqual(len(tri),ledger['added_triangles']);self.assertEqual(new.stats['triangles']-old.stats['triangles'],len(tri));self.assertGreater(float(pos[:,2].max()),4.505);self.assertGreaterEqual(float(pos[:,2].min()),4.49949);self.assertLessEqual(float(pos[:,2].max()),4.508);self.assertEqual(new.stats['degenerate_triangles'],0)
            face=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);face/=np.linalg.norm(face,axis=1)[:,None];self.assertGreater(float(np.sum(face[:,None,:]*normal[ids],axis=2).min()),.99999)
            source=old.doc['meshes'][1]['primitives'][1];sp=values(old,source,'POSITION');sn=values(old,source,'NORMAL');si=np.asarray(old.accessor(source['indices'])[1]).reshape(-1,3);flat=(sn[si][...,2]>.999999).all(axis=1)&(np.abs(sp[si][...,2]-4.5)<1e-6).all(axis=1);support=sp[si[flat],:2];e1=support[:,1]-support[:,0];e2=support[:,2]-support[:,0];den=e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0];edges=Counter()
            for points in support:
                for a,b in zip(points,np.roll(points,-1,axis=0)):edges[tuple(sorted((tuple(np.round(a,6)),tuple(np.round(b,6)))))]+=1
            boundary=np.asarray([edge for edge,n in edges.items() if n==1]);ba=boundary[:,0];bv=boundary[:,1]-ba;bl=np.sum(bv*bv,axis=1);centers=[];radii=[];occupied={};cell=.032
            for item in ledger['fragments']:
                sl=tri[item['first_triangle']:item['first_triangle']+item['triangle_count']];self.assertEqual(item['triangle_count'],4*item['sides']);self.assertGreater(float(np.einsum('ij,ij->i',sl[:,0],np.cross(sl[:,1],sl[:,2])).sum()/6),0)
                edgecount=Counter()
                for points in sl:
                    q=[tuple(x) for x in points]
                    for a,b in zip(q,q[1:]+q[:1]):edgecount[(a,b)]+=1
                self.assertTrue(all(n==1 and edgecount[(b,a)]==1 for (a,b),n in edgecount.items()))
                center=np.asarray(item['center']);diff=center-support[:,0];u=(diff[:,0]*e2[:,1]-diff[:,1]*e2[:,0])/den;v=(e1[:,0]*diff[:,1]-e1[:,1]*diff[:,0])/den;self.assertTrue(np.any((u>=-1e-7)&(v>=-1e-7)&(u+v<=1+1e-7)));radius=max(item['radii']);delta=center-ba;q=np.clip(np.sum(delta*bv,axis=1)/bl,0,1);self.assertGreater(float(np.linalg.norm(delta-q[:,None]*bv,axis=1).min()),radius+.00099);self.assertLessEqual(float(np.linalg.norm(sl[:,:,:2]-center,axis=2).max()),radius+1e-6)
                key=tuple(np.floor(center/cell).astype(int));neighbors=[pair for dx in (-1,0,1) for dy in (-1,0,1) for pair in occupied.get((key[0]+dx,key[1]+dy),())]
                for other,other_radius in neighbors:self.assertGreaterEqual(float(np.linalg.norm(center-other)),radius+other_radius+.000499)
                occupied.setdefault(key,[]).append((center,radius));centers.append(center.tolist());radii.append(radius)

    def test_preserved_120_115_canonicals_sources_and_STOP(self):
        c=self.c
        for k in ('source_delivery','accepted_variation','accepted_sill','reference'):self.assertEqual(sha(c[k]),c[k+'_sha256'])
        for p,v in json.loads(Path(c['source_delivery']).read_text())['sources'].items():self.assertEqual(sha(p),v)
        for p,v in c['recipe_dependencies'].items():self.assertEqual(sha(p),v)
        for key in ('accepted_variation','accepted_sill'):
            for row in json.loads(Path(c[key]).read_text())['models_preserved']:self.assertEqual(sha(row['path']),row['sha256'])
        for row in c['source_models']:self.assertEqual(sha(row['path']),row['sha256'])
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),c['STOP_sha256']);can=json.loads((ROOT/'output/soviet-housing-video-exterior/review-64/final-review-64.json').read_text())
        for p,v in can['protected_models'].items():self.assertEqual(sha(p),v)
        for row in can['records']:self.assertEqual(sha(row['model']),row['model_sha256'])

    def test_actual_reimported_captures_preserved_light_camera_and_new_mesh(self):
        model=OUT/'candidate/closed'/Path(self.c['source_models'][0]['path']).name
        for view in ('grain','general'):
            p=OUT/('capture-'+view)/'after/manifest.json';m=json.loads(p.read_text());control=json.loads(Path(m['control_manifest']).read_text());self.assertEqual(sha(model),m['record']['model_sha256']);self.assertEqual(sha(Path(__file__).with_name('render_grain123.py')),m['adapter_sha256']);self.assertEqual(sha(m['expanded_core']),m['expanded_core_sha256']);self.assertEqual(sha(m['control_manifest']),m['control_manifest_sha256']);s=Path(m['expanded_core']).read_text().replace('OUT = Path(%r)'%str(p.parent),'OUT = Path(%r)'%str(Path(control['expanded_core']).parent),1).replace("path = Path(%r) / ('bloco_baixo_' + variant + '.glb')"%str(model.parent),"path = Path(%r) / ('bloco_baixo_' + variant + '.glb')"%str(Path(control['record']['model']).parent),1);self.assertEqual(s,Path(control['expanded_core']).read_text());self.assertAlmostEqual(m['effective_imported_normal_strength'][0]['normal_strength'],1.65,delta=1e-6);self.assertIn('polarity122',m['effective_imported_normal_strength'][0]['image_name'])
            for row in m['record']['renders']:
                self.assertEqual(sha(row['path']),row['sha256'])
                with Image.open(row['path']) as im:im.load();self.assertEqual(im.size,(1200,900));self.assertGreater(float(np.asarray(im).std()),10)


if __name__=='__main__':
    names=['test_new_physical_shards_exist_not_only_normal_map'] if RED else [n for n in unittest.defaultTestLoader.getTestCaseNames(AggregateGeometry123) if not ('--resources' in sys.argv and 'reimported_captures' in n)];suite=unittest.TestSuite(AggregateGeometry123(n) for n in names);sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
