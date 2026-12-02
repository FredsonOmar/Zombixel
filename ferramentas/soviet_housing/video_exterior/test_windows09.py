"""Current central aperture checks; finite samples on exported triangles."""
import importlib.util,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-09'
spec=importlib.util.spec_from_file_location('geometry09',Path(__file__).with_name('test_video.py'));helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
BASE='--baseline' in sys.argv
if BASE:sys.argv.remove('--baseline')
MODELS=OUT/'baseline-review08/assets/environment_3d/soviet_housing' if BASE else OUT/'candidate'
class Windows09(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for c in ('conservado','envelhecido'):
            a=helper.Audit(MODELS/('bloco_baixo_video_'+c+'.glb'));assert not a.run()['errors'];cls.items.append((c,a))
    def test_aperture_height_reduced_without_width_or_center_shift(self):
        for c,a in self.items:
            wall=helper.geometry(a,{'exposed_aggregate_facade'})
            for f in range(1,5):
                y=.55+f*2.7
                for xx,yy,clear in ((7.5,y+.85,True),(7.5,y+.73,False),(7.5,y+2.10,True),(7.5,y+2.22,False),(7.5+.53,y+1.475,True),(7.5+.63,y+1.475,False)):
                    hits=[h for h in helper.ray((xx,yy,4.7),(0,0,-1),wall) if h<.62]
                    self.assertEqual(not bool(hits),clear,(c,f,xx,yy))
    def test_primary_frames_are_vertical_without_interior_crossbars(self):
        for c,a in self.items:
            frames=helper.geometry(a,{'painted_frames'});glass=helper.geometry(a,{'primary_window_glazing_0','primary_window_glazing_1'})
            for f in range(1,5):
                y=.55+f*2.7
                for dy in (.95,1.475,2.0):
                    for dx in (-.30,.30):
                        self.assertFalse([h for h in helper.ray((7.5+dx,y+dy,4.4),(0,0,-1),frames) if h<.5])
                        self.assertTrue(helper.ray((7.5+dx,y+dy,4.4),(0,0,-1),glass))
                    self.assertTrue(helper.ray((7.5,y+dy,4.4),(0,0,-1),frames))
if __name__=='__main__':unittest.main(verbosity=2)
