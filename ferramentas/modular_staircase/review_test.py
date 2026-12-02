"""Focused adapter tests using a scratch copy of an existing GLB, never the staircase."""
import hashlib
import importlib.util
import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

spec = importlib.util.spec_from_file_location('stair_review', Path(__file__).with_name('review.py'))
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)


class AdapterTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='stair-review-')
        self.tmp = Path(self.temp.name)
        self.old_model, self.old_out = r.MODEL, r.OUT
        r.MODEL, r.OUT = self.tmp / 'model.glb', self.tmp / 'output'
        source = r.ROOT / 'assets/environment_3d/workshop_shed/galpao_oficina.glb'
        if not source.is_file():
            self.skipTest('Workshop fixture unavailable')
        self.raw = source.read_bytes()

    def tearDown(self):
        r.MODEL, r.OUT = self.old_model, self.old_out
        self.temp.cleanup()

    def test_missing_and_corrupt_fail_before_publish(self):
        with self.assertRaises(FileNotFoundError):
            r.prepare()
        r.MODEL.write_bytes(b'not a GLB')
        with self.assertRaises(Exception):
            r.prepare()
        self.assertFalse((r.OUT / 'review.html').exists())

    def test_valid_and_bad_provenance(self):
        r.MODEL.write_bytes(self.raw)
        page, runtime, model, meta = r.prepare()
        self.assertEqual(meta['sha256'], hashlib.sha256(self.raw).hexdigest())
        self.assertGreater(meta['meshes'], 0)
        self.assertIn(b'modular-staircase', page)
        self.assertIn(b"view==='reverse'", runtime)
        self.assertEqual(model, r.MODEL)
        published = (r.OUT / 'review.html').read_bytes()
        r.MODEL.with_suffix('.asset.json').write_text(json.dumps({'sha256':'wrong','meshes':meta['meshes']}), encoding='utf-8')
        with self.assertRaises(ValueError):
            r.prepare()
        self.assertEqual((r.OUT / 'review.html').read_bytes(), published)

    def test_shared_server_auth_and_original(self):
        r.MODEL.write_bytes(self.raw)
        old_prepare = r.lifecycle.prepare
        r.lifecycle.prepare = r.prepare
        server = None
        try:
            server, meta = r.lifecycle.create_server()
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            base = 'http://127.0.0.1:' + str(server.server_address[1])
            with self.assertRaises(urllib.error.HTTPError) as error:
                urllib.request.urlopen(base + '/asset.glb')
            self.assertEqual(error.exception.code, 403)
            error.exception.close()
            from http.cookiejar import CookieJar
            opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))
            opener.open(base + '/?session=' + server.session_token).read()
            self.assertEqual(opener.open(base + '/asset.glb').read(), self.raw)
            self.assertEqual(meta['sha256'], hashlib.sha256(self.raw).hexdigest())
            with self.assertRaises(urllib.error.HTTPError) as error:
                opener.open(urllib.request.Request(base + '/asset.glb', method='POST'))
            self.assertEqual(error.exception.code, 405)
            error.exception.close()
        finally:
            if server:
                server.shutdown(); server.server_close(); thread.join()
            r.lifecycle.prepare = old_prepare


if __name__ == '__main__':
    unittest.main(verbosity=2)
