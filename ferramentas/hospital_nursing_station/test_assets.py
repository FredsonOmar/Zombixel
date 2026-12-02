"""Focused resource/preview checks, not Godot/gameplay or human art acceptance."""
from pathlib import Path
import hashlib
import importlib.util
import json
import unittest
from PIL import Image, ImageStat

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output/hospital-nursing-station'
MODEL=ROOT/'assets/environment_3d/hospital_nursing_station/hospital_nursing_station.glb'
spec=importlib.util.spec_from_file_location('nursing_audit_tests',ROOT/'ferramentas/fuel_station/validate.py')
audit_module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit_module)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class NursingAssets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meta=json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf-8'))
        cls.audit=audit_module.Audit(MODEL)
        cls.report=cls.audit.run()

    def bounds(self,name):
        node=next(n for n in self.audit.doc['nodes'] if n.get('name')==name)
        self.assertNotIn('rotation',node)
        self.assertNotIn('scale',node)
        primitive=self.audit.doc['meshes'][node['mesh']]['primitives'][0]
        pts=self.audit.accessor(primitive['attributes']['POSITION'])[1]
        t=node.get('translation',[0,0,0])
        return ([min(p[i] for p in pts)+t[i] for i in range(3)], [max(p[i] for p in pts)+t[i] for i in range(3)])

    def test_glb_geometry_and_attributes(self):
        self.assertEqual(self.report['errors'],[])
        self.assertEqual(self.report['warnings'],[])
        stats=self.report['statistics']
        self.assertEqual(stats['degenerate_triangles'],0)
        self.assertEqual(stats['meshes'],self.meta['meshes'])
        self.assertEqual(stats['triangles'],self.meta['triangles'])
        self.assertEqual(sha(MODEL),self.meta['sha256'])
        for mesh in self.audit.doc['meshes']:
            for p in mesh['primitives']:
                self.assertIn('TANGENT',p['attributes'])
        names={n.get('name') for n in self.audit.doc['nodes']}
        self.assertTrue(set(self.meta['components']).issubset(names))
        self.assertEqual(sum(n.startswith('Clipboard ') and not n.startswith('Clipboard clip') for n in names if n),3)

    def test_material_images_and_sources(self):
        stats=self.report['statistics']
        self.assertGreater(stats['images'],0)
        self.assertEqual(stats['images'],stats['decoded_images'])
        for row in self.meta['sources']:
            p=ROOT/row['path']
            self.assertEqual(sha(p),row['sha256'])
            with Image.open(p) as im:
                im.load()
                self.assertGreater(min(im.size),0)
        self.assertTrue(all('uri' not in im for im in self.audit.doc['images']))

    def test_computer_and_phone_supported_by_worktop(self):
        top=self.bounds('Continuous worktop')
        for name in ['Terminal base','Keyboard base','Phone base','Mouse']:
            a,b=self.bounds(name)
            for axis in (0,2):
                self.assertGreaterEqual(a[axis],top[0][axis]-.001,name)
                self.assertLessEqual(b[axis],top[1][axis]+.001,name)
            self.assertLess(abs(a[1]-top[1][1]),.003,name)
        for name in ['Cabinet body left','Cabinet body right']:
            self.assertAlmostEqual(self.bounds(name)[1][1],top[0][1],places=5)
        floor=self.bounds('Room floor')
        self.assertAlmostEqual(floor[1][1],0,places=5)
        for name in ['Plinth left','Plinth right','Computer unit']:
            self.assertAlmostEqual(self.bounds(name)[0][1],0,places=5)

    def test_actual_renders_match_model(self):
        rows=json.loads((OUT/'render-manifest.json').read_text(encoding='utf-8'))
        self.assertEqual(rows['model_sha256'],sha(MODEL))
        self.assertEqual({r['view'] for r in rows['images']},{'hero','front','detail'})
        for r in rows['images']:
            p=ROOT/r['file']
            self.assertEqual(sha(p),r['sha256'])
            with Image.open(p) as im:
                im.load()
                self.assertEqual(im.size,(1400,1000))
                self.assertGreater(max(ImageStat.Stat(im.convert('RGB')).stddev),5)

    def test_launcher_browser_cleanup_and_unchanged_reopen(self):
        r=json.loads((OUT/'browser-validation.json').read_text(encoding='utf-8'))
        self.assertEqual([x['mode'] for x in r['results']],['close','crash','unchanged-reopen'])
        self.assertTrue(r['orbit'] and r['zoom'])
        self.assertEqual(r['render_errors'],[])
        self.assertEqual(r['unchanged_model']['sha256'],sha(MODEL))
        for row in r['results']:
            self.assertEqual(row['sha256'],sha(MODEL))
            self.assertTrue(row['listener_closed'] and row['supervisor_closed'] and row['browser_closed'])
            self.assertEqual(row['launcher_exit'],0)

    def test_previous_asset_preserved(self):
        base=json.loads((OUT/'protected-baseline.json').read_text(encoding='utf-8'))
        previous='assets/environment_3d/hospital_entrance/hospital_entrance.glb'
        self.assertEqual(sha(ROOT/previous),base[previous])

    def test_deterministic_export(self):
        r=json.loads((OUT/'determinism.json').read_text(encoding='utf-8'))
        self.assertTrue(r['equal'])
        self.assertEqual(r['first'],r['second'])
        self.assertEqual(r['second'],sha(MODEL))

    def test_prepare_is_read_only_for_model(self):
        spec=importlib.util.spec_from_file_location('nursing_preview_test',Path(__file__).with_name('review.py'))
        m=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        before=sha(MODEL)
        page,runtime,model,meta=m.prepare()
        self.assertEqual(sha(MODEL),before)
        self.assertEqual(model,MODEL)
        self.assertIn(b'/asset.glb',page)
        self.assertNotIn(b'base64,',page)
        self.assertNotIn(b'setInterval',runtime)
        self.assertLess(len(page),12000)


if __name__=='__main__':
    unittest.main(verbosity=2)
