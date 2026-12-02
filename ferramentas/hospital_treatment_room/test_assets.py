"""Treatment-room resource/preview tests, not gameplay or human approval."""
from pathlib import Path
import hashlib
import importlib.util
import json
import math
import unittest
from PIL import Image, ImageStat

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output/hospital-treatment-room'
MODEL=ROOT/'assets/environment_3d/hospital_treatment_room/hospital_treatment_room.glb'
spec=importlib.util.spec_from_file_location('treatment_tests_audit',ROOT/'ferramentas/fuel_station/validate.py')
audit_module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit_module)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def transformed(point,node):
    if 'matrix' in node:
        m=node['matrix']
        return tuple(sum(m[c*4+r]*point[c] for c in range(3))+m[12+r] for r in range(3))
    p=[point[i]*node.get('scale',[1,1,1])[i] for i in range(3)]
    x,y,z,w=node.get('rotation',[0,0,0,1])
    uv=(y*p[2]-z*p[1],z*p[0]-x*p[2],x*p[1]-y*p[0])
    uuv=(y*uv[2]-z*uv[1],z*uv[0]-x*uv[2],x*uv[1]-y*uv[0])
    t=node.get('translation',[0,0,0])
    return tuple(p[i]+2*(w*uv[i]+uuv[i])+t[i] for i in range(3))


class TreatmentAssets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meta=json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf-8'))
        cls.audit=audit_module.Audit(MODEL)
        cls.report=cls.audit.run()
        cls.nodes=cls.audit.doc['nodes']
        cls.parents={j:i for i,n in enumerate(cls.nodes) for j in n.get('children',[])}

    def bounds(self,name):
        i=next(i for i,n in enumerate(self.nodes) if n.get('name')==name)
        prim=self.audit.doc['meshes'][self.nodes[i]['mesh']]['primitives'][0]
        points=self.audit.accessor(prim['attributes']['POSITION'])[1]
        current=i
        while True:
            points=[transformed(p,self.nodes[current]) for p in points]
            if current not in self.parents:
                break
            current=self.parents[current]
        return ([min(p[k] for p in points) for k in range(3)],[max(p[k] for p in points) for k in range(3)])

    def names(self,prefix):
        return [n['name'] for n in self.nodes if n.get('name','').startswith(prefix)]

    def test_geometry_inventory_and_ownership(self):
        self.assertEqual(self.report['errors'],[])
        self.assertEqual(self.report['warnings'],[])
        stats=self.report['statistics']
        self.assertEqual(stats['degenerate_triangles'],0)
        self.assertEqual(stats['meshes'],self.meta['meshes'])
        self.assertEqual(stats['triangles'],self.meta['triangles'])
        self.assertEqual(sha(MODEL),self.meta['sha256'])
        claim=json.loads((MODEL.parent/'production-claim.json').read_text(encoding='utf-8'))
        self.assertEqual(claim['owner'],self.meta['owner'])
        self.assertEqual(claim['id'],'hospital_treatment_room')
        present={n.get('name') for n in self.nodes}
        self.assertTrue(set(self.meta['components']).issubset(present))
        self.assertEqual(len(self.names('Screen textile panel ')),3)
        for mesh in self.audit.doc['meshes']:
            for p in mesh['primitives']:
                self.assertIn('TANGENT',p['attributes'])
                self.assertIn('TEXCOORD_0',p['attributes'])

    def test_casters_touch_floor_with_full_exported_transforms(self):
        # One millimetre tolerance accommodates faceted wheel circles.
        self.assertAlmostEqual(self.bounds('Room floor')[1][1],0,places=5)
        for prefix,expected in [('Cart caster tire',4),('Table caster tire',4),('Stand caster tire',5),('Screen caster tire',12)]:
            names=self.names(prefix)
            self.assertEqual(len(names),expected)
            for name in names:
                self.assertLessEqual(abs(self.bounds(name)[0][1]),.001,name)

    def test_trays_have_support_and_screen_clearance(self):
        top=self.bounds('Cart top tray')
        for name in self.names('Cart upright'):
            a,b=self.bounds(name)
            self.assertGreaterEqual(b[1],top[0][1])
            for axis in (0,2):
                self.assertGreaterEqual(a[axis],top[0][axis]-.001)
                self.assertLessEqual(b[axis],top[1][axis]+.001)
        table=self.bounds('Table upper tray')
        for name in self.names('Table leg'):
            a,b=self.bounds(name)
            self.assertGreaterEqual(b[1],table[0][1])
            for axis in (0,2):
                self.assertGreaterEqual(a[axis],table[0][axis]-.001)
                self.assertLessEqual(b[axis],table[1][axis]+.001)
        for name in self.names('Screen textile panel '):
            a,b=self.bounds(name)
            self.assertGreater(a[1],.35)
            self.assertLess(b[1],1.88)
        self.assertEqual(len(self.names('Stand empty hook')),16)

    def test_material_images_and_source_hashes(self):
        stats=self.report['statistics']
        self.assertGreater(stats['images'],0)
        self.assertEqual(stats['images'],stats['decoded_images'])
        for row in self.meta['sources']:
            path=ROOT/row['path']
            self.assertEqual(sha(path),row['sha256'])
            with Image.open(path) as im:
                im.load()
                self.assertGreater(min(im.size),0)
        self.assertTrue(all('uri' not in im for im in self.audit.doc['images']))

    def test_renders_match_delivered_glb(self):
        record=json.loads((OUT/'render-manifest.json').read_text(encoding='utf-8'))
        self.assertEqual(record['model_sha256'],sha(MODEL))
        self.assertEqual(record['meshes'],self.meta['meshes'])
        self.assertEqual(record['triangles'],self.meta['triangles'])
        self.assertEqual({r['view'] for r in record['images']},{'hero','front','detail'})
        for row in record['images']:
            path=ROOT/row['file']
            self.assertEqual(sha(path),row['sha256'])
            with Image.open(path) as im:
                im.load()
                self.assertEqual(im.size,(1400,1000))
                self.assertGreater(max(ImageStat.Stat(im.convert('RGB')).stddev),5)

    def test_launcher_interaction_and_cleanup(self):
        r=json.loads((OUT/'browser-validation.json').read_text(encoding='utf-8'))
        self.assertEqual([x['mode'] for x in r['results']],['close','crash','unchanged-reopen'])
        self.assertTrue(r['orbit'] and r['zoom'])
        self.assertEqual(r['render_errors'],[])
        self.assertEqual(r['unchanged_model']['sha256'],sha(MODEL))
        for row in r['results']:
            self.assertEqual(row['sha256'],sha(MODEL))
            self.assertTrue(row['listener_closed'] and row['supervisor_closed'] and row['browser_closed'])
            self.assertEqual(row['launcher_exit'],0)

    def test_rebuild_determinism(self):
        r=json.loads((OUT/'determinism.json').read_text(encoding='utf-8'))
        self.assertTrue(r['equal'])
        self.assertEqual(r['first'],r['second'])
        self.assertEqual(r['second'],sha(MODEL))

    def test_previous_assets_preserved(self):
        baseline=json.loads((OUT/'protected-baseline.json').read_text(encoding='utf-8'))
        for name in ['hospital_entrance/hospital_entrance.glb','hospital_nursing_station/hospital_nursing_station.glb']:
            path='assets/environment_3d/'+name
            self.assertEqual(sha(ROOT/path),baseline[path])

    def test_preview_prepare_does_not_rebuild_model(self):
        spec=importlib.util.spec_from_file_location('treatment_preview_test',Path(__file__).with_name('review.py'))
        module=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        before=sha(MODEL)
        page,runtime,path,meta=module.prepare()
        self.assertEqual(path,MODEL)
        self.assertEqual(sha(MODEL),before)
        self.assertIn(b'/asset.glb',page)
        self.assertNotIn(b'base64,',page)
        self.assertNotIn(b'setInterval',runtime)
        self.assertLess(len(page),12000)


if __name__=='__main__':
    unittest.main(verbosity=2)
