"""Focused adapter tests; a different model is a fixture, never the chapel."""
import hashlib
import http.client
from pathlib import Path
import threading
import unittest
import viewer_adapter as viewer


class ViewerTests(unittest.TestCase):
    def test_missing_glb(self):
        old = viewer.MODEL
        try:
            viewer.MODEL = viewer.OUT / 'nonexistent-fixture.glb'
            with self.assertRaisesRegex(FileNotFoundError, 'ainda não disponível'):
                viewer.prepare()
        finally:
            viewer.MODEL = old

    def test_fixture_and_read_only_server(self):
        old_model, old_prepare = viewer.MODEL, viewer.lifecycle.prepare
        viewer.MODEL = viewer.ROOT / 'assets/environment_3d/agricultural_grain_silo/silo_agricola.glb'
        try:
            page, runtime, frozen, meta = viewer.prepare()
            self.assertIn(b'Capela rural', page)
            self.assertIn(b"view==='reverse'", runtime)
            self.assertEqual(hashlib.sha256(frozen.read_bytes()).hexdigest(), meta['sha256'])
            viewer.lifecycle.prepare = viewer.prepare
            server, meta = viewer.lifecycle.create_server()
            t = threading.Thread(target=server.serve_forever, kwargs={'poll_interval': .05}, daemon=True)
            t.start()
            try:
                c = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
                c.request('GET', '/asset.glb')
                response = c.getresponse(); self.assertEqual(response.status, 403); response.read()
                c.request('GET', '/?session=' + server.session_token)
                response = c.getresponse(); self.assertEqual(response.status, 200)
                cookie = response.getheader('Set-Cookie').split(';')[0]; response.read()
                c.request('GET', '/asset.glb', headers={'Cookie': cookie})
                response = c.getresponse(); self.assertEqual(response.status, 200)
                self.assertEqual(hashlib.sha256(response.read()).hexdigest(), meta['sha256'])
                c.request('POST', '/', headers={'Cookie': cookie})
                response = c.getresponse(); self.assertEqual(response.status, 405); response.read(); c.close()
            finally:
                server.shutdown(); server.server_close(); t.join(3)
        finally:
            viewer.MODEL, viewer.lifecycle.prepare = old_model, old_prepare


if __name__ == '__main__':
    unittest.main()
