import unittest
import numpy as np
from extract_section import clip_polygon

class ClipTests(unittest.TestCase):
    def test_crossing_interpolates_all(self):
        p=[{'POSITION':np.array(x,dtype=float),'TEXCOORD_0':np.array(uv,dtype=float)} for x,uv in [((-1,0,0),(0,0)),((1,0,0),(1,0)),((1,1,0),(1,1))]]
        out=clip_polygon(p,0,True)
        self.assertEqual(len(out),4)
        for v in out:
            self.assertGreaterEqual(v['POSITION'][0],0)
            self.assertAlmostEqual(v['TEXCOORD_0'][0],(v['POSITION'][0]+1)/2)
    def test_outside(self):
        p=[{'POSITION':np.array(x,dtype=float)} for x in [(-2,0,0),(-1,1,0),(-1,0,1)]]
        self.assertEqual(clip_polygon(p,0,True),[])
if __name__=='__main__': unittest.main()
