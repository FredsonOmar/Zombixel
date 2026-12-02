"""Offline source-specific extraction checks; no publishing or engine import."""
import hashlib
import tempfile
import unittest
from pathlib import Path
import numpy as np
import caps

SOURCE = Path('C:/Projects/jogo godot 2/output/soviet-housing-video-exterior/review-65/entry-wall-overlays120/candidate/bloco_baixo_video_envelhecido_parede_sem_ressaltos.glb')

class CapsTest(unittest.TestCase):
    def test_source_extraction(self):
        source_bytes = SOURCE.read_bytes()
        before, original = caps._read(source_bytes)
        with tempfile.TemporaryDirectory(prefix='section01-caps-') as directory:
            paths = caps.export_caps(SOURCE, directory)
            self.assertEqual(set(paths), {'west', 'east'})
            for side, path in paths.items():
                d, blob = caps._read(path.read_bytes())
                self.assertEqual(d['images'], before['images'])
                self.assertEqual(d['materials'], before['materials'])
                self.assertEqual(blob[:len(original)], original)
                self.assertEqual(len(d['nodes']), 5)
                xvalues = []
                for node, (source_node, first, second) in zip(d['nodes'], caps._SELECTION[side]):
                    p = d['meshes'][node['mesh']]['primitives'][0]
                    src = before['meshes'][before['nodes'][source_node]['mesh']]['primitives'][0]
                    self.assertEqual(set(p['attributes']), set(src['attributes']))
                    self.assertEqual(p['material'], src['material'])
                    ix = caps._array(d, blob, p['indices']).reshape(-1, 3)
                    source_ix = caps._array(before, original, src['indices']).reshape(-1, 3)[[first, second]]
                    for key in src['attributes']:
                        actual = caps._array(d, blob, p['attributes'][key])[ix]
                        expected = caps._array(before, original, src['attributes'][key])[source_ix]
                        np.testing.assert_array_equal(actual, expected)
                    t = caps._array(d, blob, p['attributes']['POSITION'])[ix].astype(float)
                    t += np.array(node['translation'])
                    xvalues.extend(t[:,:,0].ravel())
                    normal = np.cross(t[:,1]-t[:,0], t[:,2]-t[:,0])[:,0]
                    self.assertTrue(np.all(normal < 0 if side == 'west' else normal > 0))
                    self.assertEqual(len(ix), 2) # broad faces only; no overlapping strip ends
                self.assertAlmostEqual(max(xvalues), 0.0, places=6)
                self.assertAlmostEqual(min(xvalues), 0.0, places=6)
                self.assertTrue(all(abs(x) < 1e-6 for x in xvalues), 'All terminal profiles must meet the actual join plane; no recessed roof closure')
            with self.assertRaises(FileExistsError):
                caps.export_caps(SOURCE, directory)
            self.assertEqual(hashlib.sha256(SOURCE.read_bytes()).hexdigest(), caps.SOURCE_SHA256)

if __name__ == '__main__':
    unittest.main()
