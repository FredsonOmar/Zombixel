"""Parent observer: exact non-entrance preservation and visible door criteria."""
from collections import Counter
from pathlib import Path
import hashlib,io,json,os,sys,unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-grocery-store/v8-entrance'
SOURCE=ROOT/'output/soviet-grocery-store/v7-door-metal/candidate/soviet_grocery_store_v7.glb'
MODEL=Path(os.environ.get('GROCERY_V8_MODEL',str(BASE/'candidate-c/soviet_grocery_store_v8.glb')))
RAW=Path(os.environ.get('GROCERY_V8_RAW',str(BASE/'raw-c/entrance.glb')))
sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
from validate import Audit
# Parent-defined old face inventory from inspected original construction.
OLD_ROLES={'Closed dark backing':108,'Entrance worn paint - door_frame':864,'Dusty opaque glazing - painted shelf impression':8,'Old cream notice rectangles':432,'Worn steel rails and grille':108,'Entrance worn paint - lower_panels':324}
LO=np.array([-3.89,-3.49,.67]);HI=np.array([-1.56,-3.07,3.62])


def records(a):
    result=Counter()
    for node in a.doc['nodes']:
        m=a.doc['meshes'][node['mesh']]
        for p in m['primitives']:
            attrs={k:a.accessor(v)[1] for k,v in sorted(p['attributes'].items())}
            ids=np.array(a.accessor(p['indices'])[1],dtype=int).ravel()
            role=a.doc['materials'][p['material']]['name']
            for offset in range(0,len(ids),3):
                corners=[tuple((k,tuple(v[i])) for k,v in attrs.items()) for i in ids[offset:offset+3]]
                canonical=min(tuple(corners[i:]+corners[:i]) for i in range(3))
                result[(node['name'],role,canonical)]+=1
    return result


def target(key):
    name,role,tri=key
    if role not in OLD_ROLES:return False
    xyz=np.array([dict(c)['POSITION'] for c in tri]);zup=xyz[:,[0,2,1]]*np.array([1,-1,1])
    return bool(((zup>=LO)&(zup<=HI)).all())


def node_points(a,term):
    pts=[]
    for node in a.doc['nodes']:
        if term.lower() not in node.get('name','').lower():continue
        for p in a.doc['meshes'][node['mesh']]['primitives']:
            ids=np.array(a.accessor(p['indices'])[1],dtype=int).ravel();pos=np.array(a.accessor(p['attributes']['POSITION'])[1])[ids]
            pts.extend(pos[:,[0,2,1]]*np.array([1,-1,1]))
    return np.array(pts)


class EntranceChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a=Audit(SOURCE);cls.b=Audit(MODEL);cls.r=Audit(RAW)
        cls.reports=[x.run() for x in (cls.a,cls.b,cls.r)]
        cls.old=records(cls.a);cls.new=records(cls.b);cls.raw=records(cls.r)
        cls.removed=Counter({k:v for k,v in cls.old.items() if target(k)})
    def test_audit_no_resource_errors_or_degenerate_triangles(self):
        for r in self.reports:self.assertEqual(r['errors'],[]);self.assertEqual(r['statistics']['degenerate_triangles'],0)
    def test_exact_outside_entrance_and_raw_addition(self):self.assertEqual(self.new,self.old-self.removed+self.raw)
    def test_removed_faces_exact_role_inventory_not_red_cheek_bevels(self):
        c=Counter()
        for (_,role,_),count in self.removed.items():c[role]+=count
        self.assertEqual(dict(c),OLD_ROLES)
        self.assertEqual(sum(c.values()),1844)
        self.assertEqual(self.old-self.new,self.removed)
    def test_added_faces_equal_actual_raw_attributes_materials_and_multiplicity(self):self.assertEqual(self.new-self.old,self.raw)
    def test_raw_is_flat_mesh_nodes_and_inside_declared_envelope(self):
        for node in self.r.doc['nodes']:
            self.assertEqual(set(node),{'name','mesh'});self.assertTrue(node['name'].startswith('V8 Entrance '))
        p=node_points(self.r,'V8 Entrance ');self.assertTrue(((p>=LO-.000001)&(p<=HI+.000001)).all())
    def test_original_binary_prefix_and_resource_definitions_exact(self):
        self.assertTrue(self.b.buffers[0].startswith(self.a.buffers[0]))
        for key in ('materials','images','textures','samplers','accessors','bufferViews'):
            self.assertEqual(self.a.doc[key],self.b.doc[key][:len(self.a.doc[key])])
    def test_sign_exact_no_blue_scrawl_restored(self):
        old=Counter({k:v for k,v in self.old.items() if 'ivory raised letters' in k[0]})
        new=Counter({k:v for k,v in self.new.items() if 'ivory raised letters' in k[0]})
        self.assertTrue(old);self.assertEqual(new,old)
        self.assertFalse(any('scrawl' in k[0].lower() for k in self.new))
    def test_old_image_bytes_exact_and_all_new_images_fully_decode(self):
        for audit in (self.a,self.b):
            for im in audit.doc['images']:
                with Image.open(io.BytesIO(bytes(audit.view(im['bufferView'])[0]))) as image:image.load();self.assertGreater(min(image.size),0)
        for i,im in enumerate(self.a.doc['images']):
            self.assertEqual(bytes(self.a.view(im['bufferView'])[0]),bytes(self.b.view(self.b.doc['images'][i]['bufferView'])[0]))
    def test_baseline_RED_pull_on_wrong_side_candidate_GREEN_left_pull(self):
        # Actual old handle records occupy x~-2.05, so they fail the new left criterion.
        old_handle=[k for k in self.removed if k[1]=='Worn steel rails and grille']
        old_x=np.array([dict(c)['POSITION'][0] for k in old_handle for c in k[2]])
        self.assertGreater(float(old_x.min()),-2.1)
        p=node_points(self.r,'pull');self.assertGreater(len(p),0)
        self.assertGreaterEqual(float(p[:,0].min()),-3.30);self.assertLessEqual(float(p[:,0].max()),-3.20)
        self.assertAlmostEqual(float(p[:,2].min()),1.45,delta=.035);self.assertAlmostEqual(float(p[:,2].max()),2.18,delta=.035)
    def test_central_leaf_profiles_present_around_new_opening(self):
        p=node_points(self.r,'leaf');self.assertGreater(len(p),0)
        self.assertAlmostEqual(float(p[:,0].min()),-3.35,delta=.045);self.assertAlmostEqual(float(p[:,0].max()),-2.12,delta=.045)
        self.assertLess(float(p[:,2].min()),.8);self.assertGreater(float(p[:,2].max()),2.96)
    def test_glazing_transom_and_multiple_notice_parts_present(self):
        glass=node_points(self.r,'glazing');self.assertGreater(len(glass),0)
        transom=node_points(self.r,'transom');self.assertGreater(len(transom),0)
        self.assertGreater(float(transom[:,2].max()),3.50)
        notices=[n for n in self.r.doc['nodes'] if 'notice' in n['name'].lower()]
        self.assertGreaterEqual(len(notices),8)
        n=node_points(self.r,'notice');self.assertGreater(float(n[:,2].min()),1.7);self.assertLess(float(n[:,2].max()),3.0)
    def test_previous_candidate_and_original_reference_unchanged(self):
        self.assertEqual(hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'6110605c807164e48223cc3d80132964fccfe354ddcbf3b803fa3be5b4fec63f')
        self.assertEqual(hashlib.sha256((ROOT/'references/soviet-grocery-store/user-reference.png').read_bytes()).hexdigest(),'a56e44d5d17f36480d45bd9fb062a3768fb8529b4f11252e2cc78c95de4c0416')

if __name__=='__main__':
    report=Path(os.environ.get('GROCERY_V8_REPORT',str(BASE/'preservation-final.json')))
    report.resolve().relative_to(BASE.resolve())
    if report.exists():raise FileExistsError(report)
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(EntranceChecks))
    data={'tests':r.testsRun,'passed':r.wasSuccessful(),'failures':len(r.failures),'errors':len(r.errors),'sha256':hashlib.sha256(MODEL.read_bytes()).hexdigest(),'statistics':EntranceChecks.reports[1]['statistics'],'removed_triangles':sum(EntranceChecks.removed.values()),'added_triangles':sum(EntranceChecks.raw.values()),'outside_entrance_exact':EntranceChecks.new==EntranceChecks.old-EntranceChecks.removed+EntranceChecks.raw}
    report.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8');print(json.dumps(data))
    if not r.wasSuccessful():raise SystemExit(1)
