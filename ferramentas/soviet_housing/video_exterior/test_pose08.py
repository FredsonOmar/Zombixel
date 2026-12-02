"""Review08 static primary-door pose checks against actual exported geometry."""
import importlib.util,json,math,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];ROUND=ROOT/'output/soviet-housing-video-exterior/review-08'
spec=importlib.util.spec_from_file_location('review08_geometry',Path(__file__).with_name('test_video.py'));helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
BASE='--baseline' in sys.argv
if BASE:sys.argv.remove('--baseline')
MODELS=ROUND/'baseline-review07/assets/environment_3d/soviet_housing' if BASE else ROUND/'candidate'
ANGLE=85.0
HINGE=(6.845,4.22)
def rotate(p,degrees):
    c=math.cos(math.radians(degrees));s=math.sin(math.radians(degrees));x=p[0]-HINGE[0];z=p[2]-HINGE[1]
    return (HINGE[0]+x*c-z*s,p[1],HINGE[1]+x*s+z*c)
def moving_hardware(a):
    """Select true hardware triangles through inverse old/new leaf transform."""
    angle=a.doc['nodes'][0]['extras'].get('primary_entrance_pose_degrees',48)
    offset=a.doc['nodes'][0]['extras'].get('primary_entrance_hinge_x_offset',0)
    vertical=a.doc['nodes'][0]['extras'].get('primary_entrance_vertical_offset',0)
    result=[]
    for tri in helper.geometry(a,{'galvanized_steel'}):
        local=[rotate((p[0]-offset,p[1]-vertical,p[2]),-angle) for p in tri]
        # Pull and bottom plate occupy separate, known local-coordinate boxes.
        def inside(p,lo,hi):return all(lo[i]-2e-6<=p[i]<=hi[i]+2e-6 for i in range(3))
        pull=all(inside(p,(HINGE[0]+1.1725,1.51,HINGE[1]+.02),(HINGE[0]+1.2075,1.79,HINGE[1]+.09)) for p in local)
        plate=all(inside(p,(HINGE[0]+.06,.80,HINGE[1]+.025),(HINGE[0]+1.25,1.0,HINGE[1]+.039)) for p in local)
        if pull or plate:result.append(tri)
    return result
class Pose08(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for c in ('conservado','envelhecido'):
            a=helper.Audit(MODELS/('bloco_baixo_video_'+c+'.glb'));r=a.run();assert not r['errors'];cls.items.append((c,a))
    def test_primary_leaf_actual_plane_at_new_angle(self):
        angle=math.radians(ANGLE);axis=(math.cos(angle),0,math.sin(angle));normal=(-math.sin(angle),0,math.cos(angle))
        for c,a in self.items:
            geo=helper.geometry(a,{'primary_entrance_brown_leaf'})
            for u in (.20,.655,1.12):
                for y in (1.0,1.865,2.70):
                    center=(HINGE[0]+.025+axis[0]*u,y,HINGE[1]+axis[2]*u)
                    origin=tuple(center[i]+normal[i]*.2 for i in range(3));hits=helper.ray(origin,tuple(-v for v in normal),geo)
                    self.assertTrue(hits,(c,u,y));self.assertAlmostEqual(hits[0],.175,places=4)
    def test_leaf_and_hardware_are_exact_rigid_rotations(self):
        for c,a in self.items:
            before=helper.Audit(ROUND/'baseline-review07/assets/environment_3d/soviet_housing'/a.path.name);assert not before.run()['errors']
            for name,old,new in (('leaf',helper.geometry(before,{'primary_entrance_brown_leaf'}),helper.geometry(a,{'primary_entrance_brown_leaf'})),('hardware',moving_hardware(before),moving_hardware(a))):
                self.assertTrue(old);self.assertEqual(len(old),len(new),name)
                # Export FLOAT can differ below 2e-6 after the double rotation.
                expected=[rotate(p,ANGLE-48) for tri in old for p in tri]
                actual=[p for tri in new for p in tri]
                self.assertTrue(all(max(abs((p[i]+(.025 if i==0 else -.03 if i==1 else 0))-q[i]) for i in range(3))<2e-6 for p,q in zip(expected,actual)),name)
    def test_leaf_has_no_penetration_into_fixed_entrance_boxes(self):
        for c,a in self.items:
            metal=helper.geometry(a,{'blue_green_entrance_metal'})
            leaf=helper.geometry(a,{'primary_entrance_brown_leaf'})
            # A conservative AABB separation proves no intersection with each
            # axis-aligned panel/jamb/roof/support box, not the entire scene.
            parts=[x for x in a.doc['nodes'][0]['extras']['components'] if 'center' in x and x['name'] in ('canopy_panel_front','canopy_panel_return','canopy_straight','door_jamb','door_lintel','step_lower','step_middle','step_upper','threshold_platform') and abs(x['center'][0]-7.5)<2]
            lo=[min(p[i] for t in leaf for p in t) for i in range(3)];hi=[max(p[i] for t in leaf for p in t) for i in range(3)]
            for part in parts:
                bottom=[part['center'][i]-part['size'][i]/2 for i in range(3)];top=[part['center'][i]+part['size'][i]/2 for i in range(3)]
                self.assertFalse(all(min(hi[i],top[i])-max(lo[i],bottom[i])>1e-5 for i in range(3)),part['name'])
            # Samples in the right-hand part of the opening stay clear of leaf.
            for x in (7.9,8.05):
                for y in (1.2,2.2):self.assertFalse([h for h in helper.ray((x,y,6),(0,0,-1),leaf) if h<2.1])
if __name__=='__main__':unittest.main(verbosity=2)
