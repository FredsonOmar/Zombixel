"""Final offline workshop interior acceptance, separate from human/Godot approval."""
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest
from PIL import Image

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/workshop-interior'
MODEL=ROOT/'assets/environment_3d/workshop_interior/interior_oficina.glb'


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def load_module(name,file):
    spec=importlib.util.spec_from_file_location(name,file)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


class DeliveryChecks(unittest.TestCase):
    def test_resource_audit_and_concrete_support_contract(self):
        audit=json.loads((OUT/'audit.json').read_text(encoding='utf-8'))
        self.assertEqual(audit['sha256'],sha(MODEL))
        self.assertTrue(audit['passed']);self.assertEqual(audit['issues'],[])
        self.assertEqual(audit['counts']['instances'],66)
        self.assertEqual(audit['counts']['triangles'],1848)
        self.assertEqual(len(audit['declared_contacts']),82)
        self.assertTrue(all(r['passed'] and all(r['removed_gap_penetration_lateral_controls']) for r in audit['declared_contacts']))
        self.assertEqual(audit['counts']['tangent_corners'],5544)
        self.assertEqual(len(audit['decoded_images']),6)

    def test_metadata_sources_and_protected_exterior(self):
        meta=json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf-8'))
        self.assertEqual(meta['sha256'],sha(MODEL))
        manifest=json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf-8'))
        known={m['path']:m['sha256'] for a in manifest['assets'] for m in a['maps'].values()}
        for source in meta['sources']:
            self.assertEqual(source['sha256'],known[source['path']])
            self.assertEqual(sha(ROOT/source['path']),source['sha256'])
        claim=json.loads((HERE/'ownership.json').read_text(encoding='utf-8'))
        for source in claim['protected']:
            self.assertEqual(sha(ROOT/source['path']),source['sha256'])

    def test_independent_export_is_byte_identical(self):
        proof=json.loads((OUT/'determinism.json').read_text(encoding='utf-8'))
        self.assertTrue(proof['byte_identical'])
        self.assertEqual(proof['model_sha256'],sha(MODEL))
        self.assertEqual(sha(OUT/'rebuilds/repeat.glb'),sha(MODEL))

    def test_all_reimported_renders_decode_and_match(self):
        manifests=list(OUT.glob('render-*/render-manifest.json'))
        self.assertEqual(len(manifests),1)
        manifest=json.loads(manifests[0].read_text(encoding='utf-8'))
        self.assertEqual(manifest['model_sha256'],sha(MODEL))
        self.assertEqual({r['view'] for r in manifest['images']},{'geral','interior','bancada_estante','morsa_detalhe'})
        for image in manifest['images']:
            p=ROOT/image['file'];self.assertEqual(sha(p),image['sha256'])
            with Image.open(p) as im:
                im.load();self.assertEqual(im.size,(1400,900))

    def test_actual_viewer_and_owned_process_lifetimes(self):
        report=json.loads((OUT/'browser-validation.json').read_text(encoding='utf-8'))
        self.assertEqual(report['sha256'],sha(MODEL))
        self.assertTrue(report['orbit']);self.assertTrue(report['zoom'])
        self.assertEqual(report['render_errors'],[])
        self.assertEqual([r['mode'] for r in report['results']],['close','crash','unchanged-reopen'])
        for r in report['results']:
            self.assertEqual(r['sha256'],sha(MODEL));self.assertEqual(r['launcher_exit'],0)
            self.assertTrue(r['listener_closed'] and r['browser_closed'] and r['supervisor_closed'])
        self.assertEqual(len(report['results'][0]['framing']),4)
        self.assertTrue(all(r['inside'] and r['corners']==528 for r in report['results'][0]['framing']))

    def test_builder_import_is_safe_and_routes_overrides_without_writes(self):
        builder=load_module('workshop_builder_safety',HERE/'build.py')
        before=sha(MODEL)
        with self.assertRaises(FileExistsError):builder.preflight(builder.MODEL)
        with self.assertRaises(ValueError):builder.preflight(ROOT/'assets/environment_3d/workshop_shed/should_never_exist.glb')
        target=OUT/'rebuilds/preflight_only.glb'
        self.assertFalse(target.exists());self.assertFalse(target.parent.joinpath('preflight_only.asset.json').exists())
        claim,resolved=builder.preflight(target)
        self.assertEqual(resolved,target.resolve());self.assertEqual(claim['asset_id'],'workshop_interior')
        self.assertFalse(target.exists());self.assertEqual(sha(MODEL),before)


if __name__=='__main__':unittest.main(verbosity=2)
