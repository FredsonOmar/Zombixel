"""Receiver-space cosmetic clearance, not functional weapon geometry."""
import math
import unittest
from test_scar_assets import load_glb, values, tracks

class MagazineFitTests(unittest.TestCase):
    def test_inserted_geometry_stays_inside_side_walls(self):
        doc,data=load_glb();nodes={n['name']:n for n in doc['nodes']}
        self.assertTrue({'Magwell_side_-1','Magwell_side_1','Magwell_front_wall','Magwell_rear_wall'}<=nodes.keys(),'Receiving shell must have an open lower mouth')
        pending=[nodes['MagazineModule']]; inserted=[]
        while pending:
            n=pending.pop();pending.extend(doc['nodes'][i] for i in n.get('children',[]))
            if 'mesh' not in n:continue
            for prim in doc['meshes'][n['mesh']]['primitives']:
                for x,y,z in values(doc,data,prim['attributes']['POSITION']):
                    if y>-.085:
                        inserted.append((x,y,z))
                        self.assertGreaterEqual(x,(390-412)/600-1e-6)
                        self.assertLessEqual(x,(428-412)/600+1e-6)
                        self.assertLess(abs(z),.019)
        self.assertTrue(inserted)

    def test_reload_stays_collinear_and_unrotated(self):
        doc,data=load_glb(); t=tracks(doc,data,'reload')
        times,positions=t['MagazineModule','translation'];rt,rotations=t['MagazineModule','rotation']
        self.assertLess(min(v[1] for v in positions),-.2)
        for a,b in zip(positions,positions[1:]):
            for k in range(17):
                s=k/16;v=[x*(1-s)+y*s for x,y in zip(a,b)]
                self.assertAlmostEqual(v[0],0,places=7);self.assertAlmostEqual(v[2],0,places=7)
                self.assertLessEqual(v[1],0)
        self.assertTrue(all(max(abs(x-y) for x,y in zip(q,(0,0,0,1)))<1e-7 for q in rotations))

if __name__=='__main__':unittest.main(verbosity=2)
