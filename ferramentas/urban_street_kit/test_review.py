"""Testes sem interface e sem executar Godot; modelos temporários são fixtures."""
import http.client
import tempfile
import threading
import unittest
from pathlib import Path
import review


class ReviewTest(unittest.TestCase):
    def test_fixture_routes_and_cleanup(self):
        source = review.ROOT / 'assets/environment_3d/neighborhood_shop/neighborhood_shop.glb'
        raw = source.read_bytes()
        with tempfile.TemporaryDirectory(prefix='urban-viewer-') as tmp:
            root = Path(tmp)
            with self.assertRaises(FileNotFoundError): review.prepare(root)
            for name in review.MODULES:
                (root / name).mkdir()
                (root / name / 'model.glb').write_bytes(raw)
            server, hashes = review.create_server(root)
            self.assertEqual(set(hashes), set(review.MODULES))
            port = server.server_address[1]
            thread = threading.Thread(target=server.serve_forever, kwargs={'poll_interval': .05}, daemon=True)
            thread.start()
            try:
                conn = http.client.HTTPConnection('127.0.0.1', port, timeout=5)
                def get(path, headers=None):
                    conn.request('GET', path, headers=headers or {})
                    response = conn.getresponse()
                    return response.status, dict(response.getheaders()), response.read()
                self.assertEqual(get('/')[0], 403)
                status, headers, page = get('/?session=' + server.session_token)
                self.assertEqual(status, 200)
                cookie = headers['Set-Cookie'].split(';')[0]
                for name in review.MODULES:
                    self.assertIn(name.encode(), page)
                    self.assertEqual(get('/models/' + name + '.glb', {'Cookie': cookie})[2], raw)
                (root / 'straight/model.glb').write_bytes(b'changed')
                self.assertEqual(get('/models/straight.glb', {'Cookie': cookie})[2], raw)
                self.assertEqual(get('/../../project.godot', {'Cookie': cookie})[0], 404)
                conn.request('POST', '/', headers={'Cookie': cookie, 'Content-Length': '0'})
                response = conn.getresponse(); self.assertEqual(response.status, 405); response.read()
                conn.close()
            finally:
                server.shutdown(); server.server_close(); thread.join(3)
            self.assertFalse(thread.is_alive())
            with self.assertRaises(ValueError): review.prepare(root)


if __name__ == '__main__': unittest.main()
