"""Review06: exported closure of the single reference-visible blue/white balcony."""
import importlib.util,os,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('review06_geometry',Path(__file__).with_name('test_video.py'));helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
BASE='--baseline' in sys.argv
if BASE:sys.argv.remove('--baseline')
MODELS=ROOT/'output/soviet-housing-video-exterior/review-06/baseline-review05/assets/environment_3d/soviet_housing' if BASE else ROOT/'output/soviet-housing-video-exterior/review-06/candidate'
class Balcony06(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for c in ('conservado','envelhecido'):
            a=helper.Audit(MODELS/('bloco_baixo_video_'+c+'.glb'));assert not a.run()['errors'];cls.items.append((c,a))
    def test_blue_lower_real_faces_and_white_side_above(self):
        x=13.5;base=.55+3*2.7
        for c,a in self.items:
            blue=helper.geometry(a,{'reference_balcony_blue_panels'});white=helper.geometry(a,{'reference_balcony_white_cladding'})
            for dx in (-.85,0,.85):
                self.assertTrue(helper.ray((x+dx,base+.65,6.1),(0,0,-1),blue),(c,dx,'front blue'))
            for zz in (4.75,5.10,5.45):
                self.assertTrue(helper.ray((x-1.5,base+.65,zz),(1,0,0),blue),(c,zz,'side blue'))
                self.assertTrue(helper.ray((x-1.5,base+1.8,zz),(1,0,0),white),(c,zz,'side white'))
    def test_front_glazing_not_replaced_by_white_opaque_cap(self):
        x=13.5;base=.55+3*2.7
        for c,a in self.items:
            white=helper.geometry(a,{'reference_balcony_white_cladding'});glass=helper.geometry(a,{'window_glazing','window_glazing_0','window_glazing_1','window_glazing_2'})
            for dx in (-.6,.2,.6):
                self.assertFalse([h for h in helper.ray((x+dx,base+1.8,6.1),(0,0,-1),white) if h<.6])
                self.assertTrue([h for h in helper.ray((x+dx,base+1.8,6.1),(0,0,-1),glass) if h<.6])
if __name__=='__main__':unittest.main(verbosity=2)
