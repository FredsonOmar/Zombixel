"""Isolated adapter and read-only server tests; fixture is not the laboratory."""
import importlib.util
import os
from pathlib import Path
import socket
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

spec = importlib.util.spec_from_file_location('lab_viewer', Path(__file__).with_name('viewer.py'))
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)


class ViewerTests(unittest.TestCase):
    def setUp(self):
        self.old_out, self.old_model = v.OUT, v.MODEL

    def tearDown(self):
        v.OUT, v.MODEL = self.old_out, self.old_model

    def test_missing(self):
        with tempfile.TemporaryDirectory(dir=os.environ['TMPDIR']) as d:
            v.MODEL = Path(d) / 'missing.glb'
            with self.assertRaisesRegex(FileNotFoundError, 'ainda não disponível'):
                v.prepare()

    def test_fixture_server(self):
        fixture = v.ROOT / 'assets/environment_3d/hospital_entrance/hospital_entrance.glb'
        self.assertTrue(fixture.is_file())
        with tempfile.TemporaryDirectory(dir=os.environ['TMPDIR']) as d:
            v.OUT, v.MODEL = Path(d), fixture
            page, runtime, _, meta = v.prepare()
            self.assertIn(b'hospital-laboratory', page)
            self.assertIn(b"view==='reverse'", runtime)
            self.assertGreater(meta['meshes'], 0)
            v.lifecycle.OUT, v.lifecycle.prepare = v.OUT, v.prepare
            server, actual = v.lifecycle.create_server()
            port = server.server_address[1]
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                base = f'http://127.0.0.1:{port}'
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
            with socket.socket() as sock:
                self.assertNotEqual(sock.connect_ex(('127.0.0.1', port)), 0)


if __name__ == '__main__':
    unittest.main(verbosity=2)
