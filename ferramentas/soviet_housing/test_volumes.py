"""Resource checks for compact/long architectural studies, not gameplay proof."""
import hashlib
import io
import json
import math
from pathlib import Path
import unittest
from PIL import Image
from validate import Audit

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output/soviet-housing-volumes'
EXPECTED={s+'_'+c for s in ('compacto','alongado') for c in ('conservado','envelhecido')}


class VolumeVariations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc=json.loads((OUT/'variations-manifest.json').read_text(encoding='utf-8'))
        cls.entries=[]
        for entry in cls.doc['items']:
            audit=Audit(Path(entry['model']));result=audit.run()
            cls.entries.append((entry,audit,result))

    def test_exact_batch_and_protected_prior_models(self):
        self.assertEqual({e['id'] for e,_,_ in self.entries},EXPECTED)
        self.assertEqual(len(self.entries),4)
        for path,digest in self.doc['protected_prior_models'].items():
            self.assertEqual(hashlib.sha256(Path(path).read_bytes()).hexdigest(),digest)

    def test_structures_normals_indices_and_images(self):
        for entry,audit,result in self.entries:
            self.assertEqual(hashlib.sha256(audit.path.read_bytes()).hexdigest(),entry['sha256'])
            self.assertEqual(result['errors'],[],entry['id'])
            self.assertEqual(audit.stats['degenerate_triangles'],0)
            for source in audit.doc['images']:
                image=Image.open(io.BytesIO(bytes(audit.view(source['bufferView'])[0])));image.load()
                self.assertGreater(image.width*image.height,0)
            for mesh in audit.doc['meshes']:
                for p in mesh['primitives']:
                    normals=audit.accessor(p['attributes']['NORMAL'])[1]
                    tangents=audit.accessor(p['attributes']['TANGENT'])[1]
                    self.assertEqual(len(normals),len(tangents))
                    for n,t in zip(normals,tangents):
                        self.assertTrue(all(math.isfinite(c) for c in t))
                        self.assertAlmostEqual(sum(t[i]**2 for i in range(3)),1,places=5)
                        self.assertAlmostEqual(sum(n[i]*t[i] for i in range(3)),0,places=5)
                        self.assertIn(t[3],(-1,1))

    def test_actual_modules_not_stretched_windows(self):
        for entry,audit,_ in self.entries:
            width=entry['facade_bays']*3
            mesh=next(m for m in audit.doc['meshes'] if m['name']=='window_glazing')
            points=audit.accessor(mesh['primitives'][0]['attributes']['POSITION'])[1]
            rear=[p for p in points if p[2]<-4.0]
            groups={}
            for p in rear:
                bay=round((p[0]-(-width/2+1.5))/3)
                floor=round((p[1]-1.985)/2.7)
                groups.setdefault((bay,floor),[]).append(p)
            self.assertEqual(set(groups),{(b,f) for b in range(entry['facade_bays']) for f in range(5)})
            for group in groups.values():
                # Same rear-pane bounds as the original 18-bay builder.
                self.assertAlmostEqual(max(p[0] for p in group)-min(p[0] for p in group),1.28,places=4)
                self.assertAlmostEqual(max(p[1] for p in group)-min(p[1] for p in group),1.27,places=4)

    def test_rooftop_features_stay_on_resized_deck(self):
        for entry,audit,_ in self.entries:
            half=entry['body_width']/2
            for mesh in audit.doc['meshes']:
                if not mesh['name'].startswith('roof_'):continue
                for p in mesh['primitives']:
                    positions=audit.accessor(p['attributes']['POSITION'])[1]
                    self.assertLessEqual(max(abs(v[0]) for v in positions),half+.61,mesh['name'])
                    self.assertGreaterEqual(min(v[1] for v in positions),14.20,mesh['name'])

    def test_condition_variants_share_architecture(self):
        lookup={e['id']:a for e,a,_ in self.entries}
        for design in ('compacto','alongado'):
            a,b=lookup[design+'_conservado'],lookup[design+'_envelhecido']
            def architecture(audit):
                return {m['name'].replace('aged_mineral_render','mineral_render').replace('preserved_mineral_render','mineral_render'):m for m in audit.doc['meshes'] if m['name']!='exposed_undercoat'}
            aa,bb=architecture(a),architecture(b)
            self.assertEqual(set(aa),set(bb))
            for name in aa:
                for pa,pb in zip(aa[name]['primitives'],bb[name]['primitives']):
                    for key in ('POSITION','NORMAL','TEXCOORD_0','TANGENT'):
                        self.assertEqual(a.accessor(pa['attributes'][key])[1],b.accessor(pb['attributes'][key])[1])
                    self.assertEqual(a.accessor(pa['indices'])[1],b.accessor(pb['indices'])[1])

    def test_eight_renders_are_bound_to_exact_models(self):
        camera_records={}
        for entry,_,_ in self.entries:
            record=json.loads((OUT/('render-'+entry['id']+'.json')).read_text(encoding='utf-8'))
            self.assertEqual(record['model_sha256'],entry['sha256'])
            self.assertEqual({r['view'] for r in record['renders']},{'frente','cobertura'})
            self.assertEqual(len(record['renders']),2)
            camera_records[entry['id']]={}
            for row in record['renders']:
                path=Path(row['path']);self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),row['sha256'])
                image=Image.open(path);image.load();self.assertEqual(image.size,(1600,820))
                camera_records[entry['id']][row['view']]=row['camera_xyz']
        # Both lengths use the same height, depth and explicitly matched comparison width.
        for condition in ('conservado','envelhecido'):
            for view in ('frente','cobertura'):
                for a,b in zip(camera_records['compacto_'+condition][view],camera_records['alongado_'+condition][view]):
                    self.assertAlmostEqual(a,b,places=5)


if __name__=='__main__':unittest.main(verbosity=2)
