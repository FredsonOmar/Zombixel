"""Parent observer: ten glass sheets, open apertures, retained wall and hardware."""
from pathlib import Path
from collections import Counter
import copy,hashlib,io,json,sys,unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-grocery-store/v11-all-glass'
OLD=ROOT/'output/soviet-grocery-store/v10-pull-metal/candidate/soviet_grocery_store_v10.glb'
MODEL=BASE/'candidate/soviet_grocery_store_v11.glb'
sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
from validate import Audit
CLEAR='V9 Entrance clear optical glass';OPAQUE='Dusty opaque glazing - painted shelf impression'
APERTURES=[{'id':'front_1','axis':2,'plane':3.415,'u_axis':0,'u':(-.46,1.47),'v':(1.37,3.47),'depth_end':3.14}, {'id':'front_2','axis':2,'plane':3.415,'u_axis':0,'u':(1.78,3.71),'v':(1.37,3.47),'depth_end':3.14},{'id':'front_3','axis':2,'plane':3.415,'u_axis':0,'u':(4.02,5.95),'v':(1.37,3.47),'depth_end':3.14},{'id':'side','axis':0,'plane':-6.55,'u_axis':2,'u':(-1.96,-.26),'v':(1.51,3.03),'depth_end':-6.26}]


def records(a,normalize=False):
 out=Counter()
 for node in a.doc['nodes']:
  for p in a.doc['meshes'][node['mesh']]['primitives']:
   role=a.doc['materials'][p['material']]['name'];role=CLEAR if normalize and role==OPAQUE else role
   attrs={k:a.accessor(v)[1] for k,v in sorted(p['attributes'].items())};ids=np.array(a.accessor(p['indices'])[1],dtype=int).ravel()
   for j in range(0,len(ids),3):
    corners=[tuple((k,tuple(v[i])) for k,v in attrs.items()) for i in ids[j:j+3]];canon=min(tuple(corners[i:]+corners[:i]) for i in range(3));out[(node['name'],role,canon)]+=1
 return out


def triangle_positions(key):return np.array([dict(c)['POSITION'] for c in key[2]])
def zup(tri):return tri[:,[0,2,1]]*np.array([1,-1,1])
def inside_bounds(tri,lo,hi):return bool(((tri>=np.array(lo)-2e-6)&(tri<=np.array(hi)+2e-6)).all())
def permitted_changed(key):
 role=key[1];p=zup(triangle_positions(key))
 if role=='Closed dark backing':
  boxes=[((-.52,-3.39,1.29),(1.53,-3.15,3.56)),((1.72,-3.39,1.29),(3.77,-3.15,3.56)),((3.96,-3.39,1.29),(6.01,-3.15,3.56)),((-6.54,.19,1.44),(-6.515,2.02,3.10))]
  return any(inside_bounds(p,a,b) for a,b in boxes)
 if role=='Textured weathered mineral plaster':return inside_bounds(p,(-6.5,-3.4,.34),(-6.27,3.4,4.35))
 return False


def geometry(a,roles):
 tris=[]
 for node in a.doc['nodes']:
  for p in a.doc['meshes'][node['mesh']]['primitives']:
   if a.doc['materials'][p['material']]['name'] not in roles:continue
   v=np.array(a.accessor(p['attributes']['POSITION'])[1]);idx=np.array(a.accessor(p['indices'])[1],dtype=int).reshape(-1,3);tris.extend(v[idx])
 return np.array(tris)

def hits(tris,o,d,length):
 e1=tris[:,1]-tris[:,0];e2=tris[:,2]-tris[:,0];pv=np.cross(np.broadcast_to(d,e2.shape),e2);det=np.einsum('ij,ij->i',e1,pv);ok=np.abs(det)>1e-10;inv=np.zeros(len(det));inv[ok]=1/det[ok];tv=np.asarray(o)-tris[:,0];u=np.einsum('ij,ij->i',tv,pv)*inv;q=np.cross(tv,e1);v=(q@d)*inv;t=np.einsum('ij,ij->i',e2,q)*inv
 return t[ok&(u>=-1e-8)&(v>=-1e-8)&(u+v<=1+1e-8)&(t>=0)&(t<length)]

def clear_samples(a):
 tris=geometry(a,{'Closed dark backing','Textured weathered mineral plaster'});result={}
 for ap in APERTURES:
  blocked=0;total=0;axis=ap['axis'];uaxis=ap['u_axis'];d=np.zeros(3);d[axis]=-1 if axis==2 else 1;length=abs(ap['plane']-ap['depth_end'])
  for u in np.linspace(*ap['u'],11)[1:-1]:
   for v in np.linspace(*ap['v'],11)[1:-1]:
    o=np.zeros(3);o[axis]=ap['plane']+d[axis]*.001;o[uaxis]=u;o[1]=v;total+=1;blocked+=bool(len(hits(tris,o,d,length)))
  result[ap['id']]={'blocked':blocked,'samples':total}
 return result


class AllGlassChecks(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.a=Audit(OLD);cls.b=Audit(MODEL);cls.ra=cls.a.run();cls.rb=cls.b.run();cls.old=records(cls.a,True);cls.new=records(cls.b,True)
 def test_resource_audit(self):self.assertEqual(self.rb['errors'],[]);self.assertEqual(self.rb['statistics']['degenerate_triangles'],0)
 def test_all_ten_sheets_use_same_optical_material(self):
  triangles=[];users=0
  for node in self.b.doc['nodes']:
   for p in self.b.doc['meshes'][node['mesh']]['primitives']:
    role=self.b.doc['materials'][p['material']]['name'];self.assertNotEqual(role,OPAQUE)
    if role==CLEAR:
     users+=1;v=np.array(self.b.accessor(p['attributes']['POSITION'])[1]);ids=np.array(self.b.accessor(p['indices'])[1],dtype=int).reshape(-1,3);triangles.extend(v[ids])
  self.assertEqual(users,7);self.assertEqual(len(triangles),20)
  # Ten disconnected sheet footprints; material-batch count is not a pane count.
  components=[]
  for tri in triangles:
   vertices={tuple(np.round(v,6)) for v in tri};intersect=[i for i,c in enumerate(components) if c&vertices]
   if not intersect:components.append(vertices)
   else:
    merged=vertices.copy()
    for i in reversed(intersect):merged.update(components.pop(i))
    components.append(merged)
  self.assertEqual(len(components),10)
 def test_all_materials_and_old_images_exact(self):
  self.assertEqual(self.a.doc['materials'],self.b.doc['materials'])
  for key in ('images','textures','samplers'):self.assertEqual(self.a.doc[key],self.b.doc[key])
  for old,new in zip(self.a.doc['images'],self.b.doc['images']):
   x=bytes(self.a.view(old['bufferView'])[0]);y=bytes(self.b.view(new['bufferView'])[0]);self.assertEqual(x,y)
   with Image.open(io.BytesIO(y)) as im:im.load()
 def test_nonwindow_geometry_corners_exact_and_changes_confined(self):
  removed=self.old-self.new;added=self.new-self.old;self.assertTrue(removed);self.assertTrue(added)
  self.assertTrue(all(permitted_changed(k) for k in removed),'Out-of-scope removed records')
  self.assertTrue(all(permitted_changed(k) for k in added),'Out-of-scope new records')
  protected=Counter({k:v for k,v in self.old.items() if not permitted_changed(k)});current=Counter({k:v for k,v in self.new.items() if not permitted_changed(k)});self.assertEqual(protected,current)
 def test_old_BIN_prefix_and_old_accessor_definitions_preserved(self):
  self.assertTrue(self.b.buffers[0].startswith(self.a.buffers[0]))
  for key in ('accessors','bufferViews'):self.assertEqual(self.a.doc[key],self.b.doc[key][:len(self.a.doc[key])])
 def test_baseline_RED_all_four_windows_blocked_candidate_GREEN_open(self):
  old=clear_samples(self.a);new=clear_samples(self.b)
  for name in old:self.assertGreater(old[name]['blocked'],0);self.assertEqual(new[name]['blocked'],0);self.assertEqual(new[name]['samples'],81)
 def test_side_wall_and_window_border_not_deleted(self):
  plaster=geometry(self.b,{'Textured weathered mineral plaster'});black=geometry(self.b,{'Closed dark backing'})
  for y,z in [(.23,2.27),(1.99,2.27),(1.11,1.48),(1.11,3.06)]:self.assertTrue(len(hits(plaster,[-6.56,z,-y],[1.,0,0],.32)))
  for ap in APERTURES[:3]:
   for u,z in [(ap['u'][0]-.02,2.4),(ap['u'][1]+.02,2.4),((sum(ap['u'])/2),1.34),((sum(ap['u'])/2),3.50)]:self.assertTrue(len(hits(black,[u,z,3.414],[0.,0,-1.],.30)))
 def test_side_aperture_reveals_cover_cut_wall_edges(self):
  t=geometry(self.b,{'Textured weathered mineral plaster'})
  samples=[([-6.385,2.27,-.30],[0.,0,1.],.08),([-6.385,2.27,-1.92],[0.,0,-1.],.08),([-6.385,1.55,-1.11],[0.,-1.,0.],.08),([-6.385,2.99,-1.11],[0.,1.,0.],.08)]
  for o,d,length in samples:self.assertTrue(len(hits(t,o,d,length)),f'Missing side reveal {o,d}')
 def test_entry_pull_frame_sign_and_notices_exact(self):
  protected=lambda counter:Counter({k:v for k,v in counter.items() if k[0].startswith('V8 Entrance ') or 'ivory raised letters' in k[0]})
  self.assertEqual(protected(self.old),protected(self.new))
 def test_each_cut_preserves_surface_area_outside_hole_and_adds_reveals(self):
  specs=[('Closed dark backing',(-.52,-3.39,1.29),(1.53,-3.15,3.56),1.93,2.10,.24),('Closed dark backing',(1.72,-3.39,1.29),(3.77,-3.15,3.56),1.93,2.10,.24),('Closed dark backing',(3.96,-3.39,1.29),(6.01,-3.15,3.56),1.93,2.10,.24),('Closed dark backing',(-6.54,.19,1.44),(-6.515,2.02,3.10),1.70,1.52,.025),('Textured weathered mineral plaster',(-6.5,-3.4,.34),(-6.27,3.4,4.35),1.70,1.52,.23)]
  def area(counter,role,lo,hi):
   total=0.
   for k,count in counter.items():
    if k[1]!=role:continue
    p=zup(triangle_positions(k))
    if inside_bounds(p,lo,hi):total+=float(np.linalg.norm(np.cross(p[1]-p[0],p[2]-p[0]))*.5)*count
   return total
  for role,lo,hi,w,h,depth in specs:
   measured=area(self.new,role,lo,hi)-area(self.old,role,lo,hi)
   expected=2*(w+h)*depth-2*w*h
   self.assertAlmostEqual(measured,expected,delta=.0002,msg=f'Cut area/reveal mismatch {role,lo,hi}')
 def test_baseline_bytes_unchanged(self):self.assertEqual(hashlib.sha256(OLD.read_bytes()).hexdigest(),'af3fb0c079430226f45d5f6397a4b33140c2f6413f23eb50b41145341c28bfdb')

if __name__=='__main__':
 dest=BASE/'preservation.json'
 if dest.exists():raise FileExistsError(dest)
 r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(AllGlassChecks))
 report={'tests':r.testsRun,'passed':r.wasSuccessful(),'sha256':hashlib.sha256(MODEL.read_bytes()).hexdigest(),'statistics':AllGlassChecks.rb['statistics'],'aperture_samples':clear_samples(AllGlassChecks.b),'removed_triangles':sum((AllGlassChecks.old-AllGlassChecks.new).values()),'added_triangles':sum((AllGlassChecks.new-AllGlassChecks.old).values()),'limits':'Exact unrelated corner preservation and finite aperture/border/reveal rays; not native-engine integration or exhaustive mechanical/optical certification.'}
 dest.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(report))
 if not r.wasSuccessful():raise SystemExit(1)
