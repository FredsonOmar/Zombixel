"""Offline adapter tests using an existing unrelated GLB as a fixture, never as the gateway."""
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import threading
import urllib.error
import urllib.request
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('gateway_viewer', HERE / 'viewer.py')
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)


class ViewerTest(unittest.TestCase):
    def test_adapter_and_server(self):
        fixture = v.ROOT / 'assets/environment_3d/hospital_entrance/hospital_entrance.glb'
        self.assertTrue(fixture.is_file(), 'fixture absent')
        with tempfile.TemporaryDirectory(dir=os.environ['TMPDIR']) as tmp:
            v.OUT, v.MODEL = Path(tmp), fixture
            page, runtime, model, meta = v.prepare()
            self.assertIn(b'walled-gateway', page)
            self.assertIn(b"view==='reverse'", runtime)
            self.assertEqual(model, fixture)
            self.assertGreater(meta['meshes'], 0)
            v.lifecycle.OUT, v.lifecycle.prepare = v.OUT, v.prepare
            server, actual = v.lifecycle.create_server()
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                base = 'http://127.0.0.1:%d' % server.server_address[1]
                with self.assertRaises(urllib.error.HTTPError) as denied:
                    urllib.request.urlopen(base + '/asset.glb')
                self.assertEqual(denied.exception.code, 403)
                denied.exception.close()
                opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor())
                with opener.open(base + '/?session=' + server.session_token) as response:
                    self.assertEqual(response.read(), page)
                with opener.open(base + '/asset.glb') as response:
                    self.assertEqual(response.read(), fixture.read_bytes())
                self.assertEqual(actual['sha256'], meta['sha256'])
            finally:
                server.shutdown(); server.server_close(); thread.join()
        print('fixture server, token authorization, model bytes and camera adaptation: OK')

    def test_missing(self):
        with tempfile.TemporaryDirectory(dir=os.environ['TMPDIR']) as tmp:
            v.MODEL = Path(tmp) / 'not-ready.glb'
            with self.assertRaisesRegex(FileNotFoundError, 'ainda não disponível'):
                v.prepare()
        print('missing model: explicit failure OK')


if __name__ == '__main__':
    unittest.main()
