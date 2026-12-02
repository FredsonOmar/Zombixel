"""Viewer preflight and canonical delivery checks; no build or publication.

Fixture tests reuse a different real GLB strictly as an isolated observer fixture;
they do not validate the platform. Canonical checks skip until it is published.
"""
import hashlib
import http.client
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import threading
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OUT = ROOT / 'output/industrial-maintenance-platform/viewer'
MODEL = ROOT / 'assets/environment_3d/industrial_maintenance_platform/plataforma_manutencao.glb'
FIXTURE = ROOT / 'assets/environment_3d/industrial_cylinder_storage_cage/abrigo_cilindros.glb'
spec = importlib.util.spec_from_file_location('platform_review', HERE / 'review.py')
review = importlib.util.module_from_spec(spec)
spec.loader.exec_module(review)


class ViewerPreflight(unittest.TestCase):
    def setUp(self):
        OUT.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(prefix='fixture-', dir=OUT)
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.model = self.folder / 'plataforma_manutencao.glb'
        shutil.copyfile(FIXTURE, self.model)
        shutil.copyfile(FIXTURE.with_suffix('.asset.json'), self.model.with_suffix('.asset.json'))
        self.assets = patch.object(review, 'ASSETS', self.folder)
        self.assets.start()
        self.addCleanup(self.assets.stop)
        self.output = patch.object(review, 'OUT', self.folder)
        self.output.start()
        self.addCleanup(self.output.stop)

    def test_prepare_and_anchor_contract(self):
        routes, meta = review.prepare()
        self.assertEqual(routes['/asset.glb'][0], self.model.read_bytes())
        self.assertEqual(meta['sha256'], hashlib.sha256(self.model.read_bytes()).hexdigest())
        self.assertIn('Plataforma de manutenção'.encode(), routes['/'][0])
        self.assertIn(b"radius/Math.sin", routes['/ui/viewer.js'][0])
        with self.assertRaises(ValueError):
            review.replace_once('x x', 'x', 'y')

    def test_wrong_hash_and_ambiguous_model_rejected(self):
        sidecar = self.model.with_suffix('.asset.json')
        meta = json.loads(sidecar.read_text(encoding='utf-8'))
        meta['sha256'] = '0' * 64
        sidecar.write_text(json.dumps(meta), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'hash/inventory'):
            review.prepare()
        (self.folder / 'unexpected.glb').write_bytes(b'not a model')
        with self.assertRaisesRegex(ValueError, 'exactly one'):
            review.prepare()

    def test_server_read_only_and_authenticated(self):
        server, meta = review.create_server()
        thread = threading.Thread(target=server.serve_forever, kwargs={'poll_interval': .05}, daemon=True)
        thread.start()
        def stop():
            server.shutdown(); server.server_close(); thread.join(2)
        self.addCleanup(stop)
        port = server.server_address[1]
        c = http.client.HTTPConnection('127.0.0.1', port, timeout=5)
        self.addCleanup(c.close)
        c.request('GET', '/asset.glb'); response = c.getresponse(); self.assertEqual(response.status, 403); response.read()
        c.request('GET', '/?session=' + server.session_token); response = c.getresponse(); self.assertEqual(response.status, 200)
        cookie = response.getheader('Set-Cookie').split(';')[0]; response.read()
        c.request('GET', '/asset.glb', headers={'Cookie': cookie}); response = c.getresponse(); self.assertEqual(response.status, 200)
        self.assertEqual(hashlib.sha256(response.read()).hexdigest(), meta['sha256'])
        c.request('POST', '/', headers={'Cookie': cookie}); response = c.getresponse(); self.assertEqual(response.status, 405); response.read()


class CanonicalDelivery(unittest.TestCase):
    def test_canonical_viewer_and_browser_receipt(self):
        if not MODEL.is_file():
            self.skipTest('Canônico ainda não publicado; teste real pendente')
        routes, meta = review.prepare()
        digest = hashlib.sha256(MODEL.read_bytes()).hexdigest()
        self.assertEqual(meta['sha256'], digest)
        self.assertEqual(routes['/asset.glb'][0], MODEL.read_bytes())
        receipt = json.loads((OUT / 'browser-validation.json').read_text(encoding='utf-8'))
        self.assertEqual(receipt['id'], 'industrial_maintenance_platform')
        self.assertEqual(receipt['sha256'], digest)
        self.assertEqual(receipt['adapter_sha256'], hashlib.sha256((HERE / 'review.py').read_bytes()).hexdigest())
        self.assertTrue(receipt['orbit'] and receipt['zoom'] and receipt['reset_framing'])
        self.assertEqual(receipt['errors'], [])
        self.assertEqual([r['mode'] for r in receipt['results']], ['close', 'crash', 'unchanged-reopen'])
        self.assertEqual(len(receipt['results'][0]['views']), 4)
        for v in receipt['results'][0]['views']:
            self.assertTrue(v['inside']); self.assertEqual(v['corners'], meta['meshes'] * 8)
        for row in receipt['results']:
            self.assertEqual(row['sha256'], digest)
            self.assertEqual(row['launcher_exit'], 0)
            self.assertTrue(row['listener_closed'] and row['supervisor_closed'] and row['browser_closed'])
        self.assertEqual(set(receipt['artifacts']), {'browser-hero.png', 'browser-front.png', 'browser-reverse.png', 'browser-top.png'})
        for name, expected in receipt['artifacts'].items():
            self.assertEqual(hashlib.sha256((OUT / name).read_bytes()).hexdigest(), expected)


if __name__ == '__main__':
    unittest.main(verbosity=2)
