"""Resource/geometry contracts on real barrier exports, not gameplay."""
from pathlib import Path
import os,struct,tempfile,unittest
from unittest.mock import patch
import numpy as np
import geometry_common as c
import test_geometry as g
import test_joints as j
import check_material as m
import build_all as b
import audit_export as a
OUT=c.ROOT/'output/road-concrete-jersey-barrier'
class Acceptance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path=OUT/'staging/final-b.glb';cls.nodes=c.collect(cls.path)
        cls.repair_input=OUT/'staging/parent-corrected-raw.glb';cls.old=OUT/'initial-checkpoint/raw-a.glb'
    def test_current_resource(self):self.assertTrue(a.audit(self.path)['passed'])
    def test_current_material_slots(self):self.assertTrue(m.inspect(self.path)['passed'])
    def test_original_missing_material_rejected(self):self.assertFalse(m.inspect(self.old)['passed'])
    def test_original_invalid_tangents_rejected(self):self.assertFalse(a.audit(self.old)['passed'])
    def test_current_ground_profile_recess(self):self.assertTrue(g.run(self.nodes)['passed'])
    def test_closed_shell_and_negative_controls(self):self.assertTrue(j.run(self.nodes)['passed'])
    def test_entire_assembly_raised_rejected(self):self.assertFalse(g.inspect([(n,f+[0,0,.03]) for n,f in self.nodes])['passed'])
    def test_missing_face_rejected(self):self.assertFalse(j.inspect([(n,f[:-1]) for n,f in self.nodes])['passed'])
    def test_nearest_hit_independent_triangle_order(self):
        f=self.nodes[0][1]
        for o,d in (([-.9,0,1],[0,0,-1]),([-1.6,0,.38],[1,0,0])):
            self.assertAlmostEqual(float(min(g.distances(f,o,d,.3))),float(min(g.distances(f[::-1],o,d,.3))))
    def test_repair_only_w_and_idempotence(self):
        parser=c.load('barrier_invariance_parser',c.ROOT/'ferramentas/fuel_station/validate.py');audit=parser.Audit(self.repair_input);audit.run();doc=audit.doc
        raw=self.repair_input.read_bytes();base=28+struct.unpack_from('<I',raw,12)[0];allowed=set()
        for mesh in doc['meshes']:
            for p in mesh['primitives']:
                acc=doc['accessors'][p['attributes']['TANGENT']];view=doc['bufferViews'][acc['bufferView']]
                for i in range(acc['count']):
                    off=base+view.get('byteOffset',0)+acc.get('byteOffset',0)+i*view.get('byteStride',16)+12;allowed.update(range(off,off+4))
        with tempfile.TemporaryDirectory(prefix='barrier-repair-',dir=os.environ['TMPDIR']) as directory:
            fixed=Path(directory)/'fixed.glb';second=Path(directory)/'second.glb';b.repair(self.repair_input,fixed)
            value=fixed.read_bytes();changes={i for i,(x,y) in enumerate(zip(raw,value)) if x!=y}
            self.assertEqual(len(raw),len(value));self.assertTrue(changes);self.assertTrue(changes<=allowed)
            b.repair(fixed,second);self.assertEqual(value,second.read_bytes())
            mixed=bytearray(value);off=min(allowed);struct.pack_into('<f',mixed,off,-struct.unpack_from('<f',mixed,off)[0]);p=Path(directory)/'mixed.glb';p.write_bytes(mixed);out=Path(directory)/'refused.glb'
            with self.assertRaises(ValueError):b.repair(p,out)
            self.assertFalse(out.exists())
    def test_staging_rebuild_claim_guards(self):
        claim={'asset_id':'road_concrete_jersey_barrier','owner':'fuel-market-urban-industrial-follow-on','status':'reserved','token':'synthetic-fixture'};production={'asset_id':claim['asset_id'],'owner':claim['owner']}
        for status in ('reserved','visual_resource_delivered_human_engine_integration_pending'):
            with patch.object(b,'read',side_effect=[dict(claim,status=status),production]):self.assertEqual(b.guard(),claim['token'])
        for change in ({'owner':'foreign'},{'status':'released'},{'token':''}):
            with patch.object(b,'read',side_effect=[dict(claim,**change),production]):
                with self.assertRaises(ValueError):b.guard()
if __name__=='__main__':unittest.main(verbosity=2)
