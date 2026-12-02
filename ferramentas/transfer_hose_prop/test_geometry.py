"""The exact exported hollow hose, not its convex hull."""
from pathlib import Path
import unittest
import numpy as np
import check_geometry as audit
MODEL=Path(__file__).resolve().parents[2]/'output/transfer-hose-prop/staging/final-b.glb'

class Geometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.nodes=audit.g.collect(MODEL);cls.faces=cls.nodes[0][1]
    def test_actual_nominal_shell(self):
        r=audit.inspect(self.nodes);self.assertTrue(r['passed'],r['errors']);self.assertEqual(r['topology']['components'],1);self.assertEqual(r['topology']['euler'],0)
    def test_all_vertices_and_oriented_surface_patches(self):
        r=audit.nominal_match(self.faces);self.assertTrue(r['passed']);self.assertEqual(r['nominal_vertices'],1632);self.assertEqual(r['nominal_triangles'],3264)
    def test_removed_triangle_rejected(self):
        r=audit.inspect([(self.nodes[0][0],self.faces[1:])]);self.assertFalse(r['passed']);self.assertFalse(r['topology']['passed'])
    def test_reversed_inner_wall_rejected(self):
        f=self.faces.copy();ids=audit.match_indices(f);i=next(i for i,row in enumerate(ids) if min(row)>=816);f[i]=f[i,::-1]
        self.assertFalse(audit.nominal_match(f)['passed']);self.assertFalse(audit.topology(f)['passed'])
    def test_inner_radius_changed_rejected(self):
        v,faces,centers,tangents=audit.nominal();v[816:]=v[816:]+.001*(v[816:]-np.repeat(centers,16,axis=0))/.008
        self.assertFalse(audit.nominal_match(v[faces])['passed'])
    def test_longitudinal_seam_split_rejected(self):
        f=self.faces.copy();f[0,0]+=[0,0,.0001];self.assertFalse(audit.topology(f)['passed'])
    def test_duplicate_surface_rejected(self):
        f=np.concatenate([self.faces,self.faces[:1]]);self.assertFalse(audit.nominal_match(f)['passed']);self.assertFalse(audit.topology(f)['passed'])
    def test_both_end_lumens_reject_discs(self):
        for end in (0,50):
            cap=audit.end_disc(end);f=np.concatenate([self.faces,cap]);r=audit.lumen_rays(f)
            self.assertTrue(any(not p['passed'] for p in r if p['ring']==end));self.assertTrue(all(p['passed'] for p in audit.lumen_rays(self.faces)))
    def test_inner_obstruction_rejected(self):
        block=audit.box([.198,-.203,.010],[.202,-.197,.014]);f=np.concatenate([self.faces,block]);self.assertFalse(audit.nominal_match(f)['passed'])
        # Explicit transverse clearance segment in the first straight lumen.
        hits=audit.segment_hits(f,[.20,-.21,.012],[.20,-.19,.012]);self.assertTrue(len(hits)>0)
        self.assertEqual(len(audit.segment_hits(self.faces,[.20,-.21,.012],[.20,-.19,.012])),0)
    def test_wall_hits_require_inner_and_outer_surface(self):
        rows=audit.wall_rays(self.faces);self.assertTrue(all(r['passed'] for r in rows));self.assertEqual(len(rows),408)
    def test_raised_and_buried_datum_rejected(self):
        for dz in (.002,-.002):self.assertFalse(audit.inspect([(self.nodes[0][0],self.faces+[0,0,dz])])['passed'])
    def test_u_gap_blocker_rejected(self):
        block=audit.box([-.02,-.20,0],[.02,-.10,.024]);bad=audit.gap_rays(np.concatenate([self.faces,block]));self.assertTrue(any(not r['passed'] for r in bad));self.assertTrue(all(r['passed'] for r in audit.gap_rays(self.faces)))

if __name__=='__main__':unittest.main(verbosity=2)
