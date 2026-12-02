"""Actual raw/final exports: resources, tangent repair scope and mutation rejection."""
from pathlib import Path
import json
import os
import struct
import tempfile
import unittest
import build_pair
import check_resource

ROOT=Path(__file__).resolve().parents[2]
STAGE=ROOT/'output/park-stone-sundial/staging'

class Resources(unittest.TestCase):
    def test_raw_tangent_defect_is_not_accepted(self):
        report=check_resource.inspect(STAGE/'raw-a.glb')
        self.assertFalse(report['passed'])
        self.assertEqual(report['tangent']['bad_corners'],1332)
        self.assertEqual(report['additional_errors'],[])
    def test_current_resources_and_material_pixels(self):
        report=check_resource.inspect(STAGE/'final-b.glb')
        self.assertTrue(report['passed'])
        self.assertEqual(report['normal_winding']['corners'],1332)
        self.assertEqual({row['name'] for row in report['material_bindings']},{'Mineral matte analytical','Subdued bronze-like analytical'})
        self.assertTrue(all(row['analytical_factors_match'] and row['images']==0 for row in report['material_bindings']))
    def test_fresh_pair_matches_exactly(self):
        self.assertEqual((STAGE/'final-a.glb').read_bytes(),(STAGE/'final-b.glb').read_bytes())
    def test_only_tangent_w_changes_and_mixed_signs_rejected(self):
        repair=build_pair.load('sundial_test_repair',ROOT/'ferramentas/rural_fence_stile/build_all.py')
        validator=build_pair.load('sundial_test_parser',ROOT/'ferramentas/fuel_station/validate.py')
        rawpath=STAGE/'raw-build-b.glb'
        raw=rawpath.read_bytes();final=(STAGE/'final-b.glb').read_bytes()
        audit=validator.Audit(rawpath);audit.run()
        base=28+struct.unpack_from('<I',raw,12)[0]
        allowed=set();offsets=[]
        for mesh in audit.doc['meshes']:
            for primitive in mesh['primitives']:
                acc=audit.doc['accessors'][primitive['attributes']['TANGENT']]
                view=audit.doc['bufferViews'][acc['bufferView']]
                for index in range(acc['count']):
                    off=base+view.get('byteOffset',0)+acc.get('byteOffset',0)+index*view.get('byteStride',16)+12
                    offsets.append(off);allowed.update(range(off,off+4))
        self.assertEqual(len(raw),len(final))
        changed={i for i,(a,b) in enumerate(zip(raw,final)) if a!=b}
        self.assertTrue(changed);self.assertTrue(changed<=allowed)
        with tempfile.TemporaryDirectory(prefix='sundial-w-controls-',dir=os.environ['TMPDIR']) as directory:
            folder=Path(directory);second=folder/'idempotent.glb'
            repair.repair(STAGE/'final-b.glb',second)
            self.assertEqual(second.read_bytes(),final)
            mixed=bytearray(final);off=offsets[0];value=struct.unpack_from('<f',mixed,off)[0]
            struct.pack_into('<f',mixed,off,-value)
            bad=folder/'mixed.glb';bad.write_bytes(mixed);target=folder/'rejected.glb'
            with self.assertRaises(ValueError):
                repair.repair(bad,target)
            self.assertFalse(target.exists())

if __name__=='__main__':
    unittest.main(verbosity=2)
