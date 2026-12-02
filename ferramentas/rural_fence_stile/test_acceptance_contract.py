"""Regression controls on real current/frozen beehive exports and guarded repair."""
from pathlib import Path
import hashlib
import os
import struct
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
import geometry_common as c
import test_geometry as g
import test_joints as j
import build_all as b
import audit_export as a
import check_material as material
import check_normals as normal

OUT=c.ROOT/'output/rural-fence-stile'
class Acceptance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path=OUT/'staging/final-p-b.glb';cls.nodes=c.collect(cls.path)
        cls.old=OUT/'initial-checkpoint/raw-a.glb'
    def test_current_resource_tangent(self):self.assertTrue(a.audit(self.path)['passed'])
    def test_current_negative_spaces(self):self.assertTrue(g.run(self.nodes)['passed'])
    def test_current_contacts_and_intersections(self):self.assertTrue(j.run(self.nodes)['passed'])
    def test_original_incomplete_tread_bearings_rejected(self):self.assertFalse(j.run(c.collect(self.old))['passed'])
    def test_frozen_tangent_defect_still_rejected(self):self.assertFalse(a.audit(self.old)['passed'])
    def test_single_missing_foot_rejected(self):self.assertFalse(j.inspect([(n,f) for n,f in self.nodes if n!='support_l_near'],j.common.helper())['passed'])
    def test_single_raised_leg_rejected(self):
        nodes=[(n,f+np.array([0,.03,0]) if n=='handhold_post' else f) for n,f in self.nodes]
        self.assertFalse(j.inspect(nodes,j.common.helper())['passed'])
    def test_actual_aperture_cap_rejected(self):
        cap=np.array([[[-1.1,-.2,.05],[1.1,-.2,.05],[1.1,.2,.05]],[[-1.1,-.2,.05],[1.1,.2,.05],[-1.1,.2,.05]]])
        self.assertFalse(g.inspect(self.nodes+[('synthetic_cap',cap)])['passed'])
    def test_repair_only_w_and_idempotence(self):
        parser=c.load('picnic_repair_test_parser',c.ROOT/'ferramentas/fuel_station/validate.py');repair_source=OUT/'staging/raw-p-b.glb';audit=parser.Audit(repair_source);audit.run();doc=audit.doc
        raw=repair_source.read_bytes();base=28+struct.unpack_from('<I',raw,12)[0];allowed=set()
        for mesh in doc['meshes']:
            for primitive in mesh['primitives']:
                acc=doc['accessors'][primitive['attributes']['TANGENT']];view=doc['bufferViews'][acc['bufferView']]
                for i in range(acc['count']):
                    off=base+view.get('byteOffset',0)+acc.get('byteOffset',0)+i*view.get('byteStride',16)+12
                    allowed.update(range(off,off+4))
        with tempfile.TemporaryDirectory(prefix='picnic-repair-',dir=os.environ['TMPDIR']) as directory:
            target=Path(directory)/'repaired.glb';second=Path(directory)/'second.glb';b.repair(repair_source,target)
            fixed=target.read_bytes();changed={i for i,(x,y) in enumerate(zip(raw,fixed)) if x!=y}
            self.assertEqual(len(raw),len(fixed));self.assertTrue(changed);self.assertTrue(changed<=allowed)
            b.repair(target,second);self.assertEqual(fixed,second.read_bytes())
            data=bytearray(fixed);offset=min(allowed);value=struct.unpack_from('<f',data,offset)[0];struct.pack_into('<f',data,offset,-value)
            mixed=Path(directory)/'mixed.glb';mixed.write_bytes(data);rejected=Path(directory)/'must-not-write.glb'
            with self.assertRaises(ValueError):b.repair(mixed,rejected)
            self.assertFalse(rejected.exists())
    def test_all_specific_interface_negative_controls(self):
        r=j.run(self.nodes)
        self.assertEqual(len(r['interface_mutations']),18)
        self.assertTrue(r['negative_controls']['all_interface_mutations'])
    def test_transformed_normal_winding(self):
        r=normal.inspect(self.path)
        self.assertTrue(r['passed']);self.assertEqual(r['checked_corners'],936)
        self.assertTrue(all(r['inverted_attribute_controls']))
    def test_current_material_bindings(self):self.assertTrue(material.inspect(self.path)['passed'])
    def test_rebuild_guards(self):
        claim={'asset_id':'rural_fence_stile','owner':'fuel-market-urban-industrial-follow-on','status':'reserved','token':'synthetic-not-a-secret'}
        production={'asset_id':claim['asset_id'],'owner':claim['owner']}
        for status in ('reserved','visual_resource_delivered_human_engine_integration_pending'):
            with patch.object(b,'read',side_effect=[dict(claim,status=status),production]):self.assertEqual(b.guard(),claim['token'])
        for change in ({'owner':'foreign'},{'status':'released'},{'asset_id':'foreign'},{'token':''}):
            with patch.object(b,'read',side_effect=[dict(claim,**change),production]):
                with self.assertRaises(ValueError):b.guard()

if __name__=='__main__':unittest.main(verbosity=2)
