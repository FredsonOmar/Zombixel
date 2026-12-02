"""Review03 exported-geometry and current-render acceptance; not visual approval."""
import hashlib,importlib.util,json,io,math,sys,unittest
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('video_geometry_helpers',Path(__file__).parent/'test_video.py');helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
sys.path.insert(0,str(ROOT/'ferramentas/structure_completion_batch'))
from tangent_check import audit_tangent_basis
ROUND=ROOT/'output/soviet-housing-video-exterior/review-04';OUT=ROUND.parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


class FidelityChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for c in ('conservado','envelhecido'):
            a=helper.Audit(ROOT/'assets/environment_3d/soviet_housing'/('bloco_baixo_video_'+c+'.glb'));r=a.run()
            if r['errors']:raise AssertionError(r['errors'])
            cls.items.append((c,a,r))

    def test_owner_protected_models_and_baseline02(self):
        self.assertEqual(json.loads((ROUND/'production-claim.json').read_text())['owner'],'soviet-housing-conversation-video-exterior')
        baseline=json.loads((ROUND/'baseline-review03/snapshot.json').read_text())
        for item in baseline.values():self.assertEqual(sha(item['snapshot']),item['sha256'])
        protected=json.loads((OUT/'protected-before.json').read_text());self.assertEqual(len(protected),14)
        for p,h in protected.items():self.assertEqual(sha(p),h)
        for name in ('build.py','materials.py','render.py','rooftop.py'):
            self.assertEqual(sha(ROOT/'ferramentas/soviet_housing'/name),sha(OUT/'source-before'/name))

    def test_resources_images_and_derivative_tangents(self):
        for c,a,r in self.items:
            self.assertEqual(r['errors'],[]);self.assertEqual(a.stats['degenerate_triangles'],0)
            self.assertTrue(audit_tangent_basis(a)['passed'])
            for src in a.doc['images']:
                im=Image.open(io.BytesIO(bytes(a.view(src['bufferView'])[0])));im.load();self.assertGreater(im.width*im.height,0)
            for node in a.doc['nodes']:
                self.assertEqual(node.get('translation',[0,0,0]),[0,0,0]);self.assertEqual(node.get('rotation',[0,0,0,1]),[0,0,0,1]);self.assertNotIn('matrix',node)

    def test_body_and_roof02_unchanged(self):
        for c,a,r in self.items:
            meta=a.doc['nodes'][0]['extras'];self.assertEqual((meta['floors'],meta['facade_bays'],meta['body_width'],meta['body_depth']),(5,18,54,9))
            old=helper.Audit(ROUND/'baseline-review03/assets/environment_3d/soviet_housing'/a.path.name);self.assertEqual(old.run()['errors'],[])
            for name in ('roof_membrane','roof_service_render'):
                self.assertEqual(helper.surface_vertices(a,name),helper.surface_vertices(old,name))
            # Exterior fascia changed below floor2; roof metal must be identical above.
            select=lambda obj:{v for v in helper.surface_vertices(obj,'weathered_roof_metal') if v[1]>13.8}
            self.assertEqual(select(a),select(old))

    def test_conditions_same_architecture_except_paint(self):
        a,b=[item[1] for item in self.items];names={m['name'] for m in a.doc['meshes']}&{m['name'] for m in b.doc['meshes']}
        for name in names-{'exposed_undercoat'}:self.assertEqual(helper.shape(a,name),helper.shape(b,name),name)

    def test_ninety_wall_openings_and_recess_depth(self):
        for c,a,r in self.items:
            wall=helper.geometry(a,{'exposed_aggregate_facade'});dark=helper.geometry(a,{'recess_shadow'})
            for bay in range(18):
                for f in range(5):
                    x=-25.5+3*bay;y=.55+f*2.7+1.5
                    self.assertFalse([h for h in helper.ray((x,y,4.6),(0,0,-1),wall) if h<.48],(bay,f))
            for x in (-16.5,7.5,22.5):
                hits=helper.ray((x+.5,1.7,6.2),(0,0,-1),wall+dark)
                self.assertTrue(hits);self.assertAlmostEqual(6.2-hits[0],3.8325,places=4)

    def test_sheet_panels_and_canopy_contact(self):
        for c,a,r in self.items:
            metal=helper.geometry(a,{'blue_green_entrance_metal'});concrete=helper.geometry(a,{'exposed_concrete'})
            for x in (-16.5,7.5,22.5):
                for side in (-1,1):
                    xx=x+side*1.08
                    top=helper.ray((xx,3.08,5.37),(0,-1,0),metal);self.assertTrue(top)
                    underside=helper.ray((xx,2.9,5.37),(0,1,0),concrete);self.assertTrue(underside)
                    self.assertAlmostEqual(3.08-top[0],3.02,places=4);self.assertAlmostEqual(2.9+underside[0],3.02,places=4)
                    ground=helper.ray((xx,-.1,5.37),(0,1,0),metal);self.assertTrue(ground);self.assertAlmostEqual(-.1+ground[0],0,places=4)
                    for dx in (-.18,.18):
                        hit=helper.ray((xx+dx,1.0,5.7),(0,0,-1),metal);self.assertTrue(hit);self.assertLess(hit[0],.31)
                    # Return is a thin sheet continuing back, not another solid column.
                    hit=helper.ray((x+side*1.5,1.0,4.95),(-side,0,0),metal);self.assertTrue(hit);self.assertAlmostEqual(hit[0],.18,places=4)

    def test_taller_window_proportions_in_real_wall_apertures(self):
        for c,a,r in self.items:
            wall=helper.geometry(a,{'exposed_aggregate_facade'})
            for bay,f in ((2,1),(6,2),(10,3),(14,2)):
                x=-25.5+bay*3;base=.55+f*2.7
                # Boundary samples straddle the authored opening, not builder labels.
                for xx,y,clear in ((x+.53,base+1.4,True),(x+.63,base+1.4,False),(x,base+.65,True),(x,base+.55,False),(x,base+2.30,True),(x,base+2.40,False)):
                    hits=[t for t in helper.ray((xx,y,4.7),(0,0,-1),wall) if t<.62]
                    self.assertEqual(not bool(hits),clear,(c,bay,f,xx,y))

    def test_repair_rings_do_not_cap_aperture(self):
        for c,a,r in self.items:
            repairs=helper.geometry(a,{'local_mortar_repairs'})
            for bay in (10,11,12):
                for f in range(5):
                    if bay==11 and f==0: continue
                    x=-25.5+bay*3; y=.55+f*2.7
                    for dx in (-.45,0,.45):
                        for dy in (.70,1.4,2.25):
                            self.assertFalse(helper.ray((x+dx,y+dy,4.7),(0,0,-1),repairs),(c,bay,f,dx,dy))
                    for dx,dy in ((-.66,1.4),(.66,1.4),(0,.52),(0,2.43)):
                        self.assertTrue(helper.ray((x+dx,y+dy,4.7),(0,0,-1),repairs),(c,bay,f,dx,dy))

    def test_steps_ground_and_sill_contact(self):
        for c,a,r in self.items:
            geo=helper.geometry(a,{'exposed_concrete'})
            for x in (-16.5,7.5,22.5):
                for z,height in ((5.66,.18),(5.32,.36),(4.98,.55),(4.485,.73)):
                    hit=helper.ray((x,1.1,z),(0,-1,0),geo);self.assertTrue(hit);self.assertAlmostEqual(1.1-hit[0],height,places=4)
                    hit=helper.ray((x,-.1,z),(0,1,0),geo);self.assertTrue(hit);self.assertAlmostEqual(-.1+hit[0],0,places=4)

    def test_open_leaf_real_triangle_pose_and_clear_side(self):
        for c,a,r in self.items:
            geo=helper.geometry(a,{'blue_green_entrance_metal'})
            angle=math.radians(48);axis=(math.cos(angle),0,math.sin(angle));normal=(-math.sin(angle),0,math.cos(angle))
            for x in (-16.5,7.5,22.5):
                hinge=x-.655;center=(hinge+axis[0]*.655,1.865,4.22+axis[2]*.655)
                origin=tuple(center[i]+normal[i]*.2 for i in range(3));hit=helper.ray(origin,tuple(-v for v in normal),geo)
                self.assertTrue(hit);self.assertAlmostEqual(hit[0],.175,places=4)
                self.assertFalse([h for h in helper.ray((x+.57,1.8,4.4),(0,0,-1),geo) if h<.40])
            self.assertFalse(a.doc.get('animations'))

    def test_equipment_case_has_actual_support(self):
        for c,a,r in self.items:
            case=helper.geometry(a,{'external_equipment_painted_case'});steel=helper.geometry(a,{'galvanized_steel'})
            for side in (-1,1):
                x=4.5+side*.28
                bottom=helper.ray((x,3.295,4.75),(0,1,0),case);foot=helper.ray((x,3.32,4.75),(0,-1,0),steel)
                self.assertTrue(bottom);self.assertTrue(foot)
                self.assertAlmostEqual(3.295+bottom[0],3.31,places=4);self.assertAlmostEqual(3.32-foot[0],3.31,places=4)
            lamp=next(m for m in a.doc['materials'] if m['name']=='entrance_lamp_warm_diffuser')
            self.assertGreater(sum(lamp['emissiveFactor']),3)

    def test_renders_current_hashes_and_baseline02_cameras(self):
        doc=json.loads((ROUND/'final/manifest.json').read_text());old=json.loads((ROUND/'baseline-review03/output/soviet-housing-video-exterior/review-03/final/manifest.json').read_text())
        before={r['variant']:r for r in old['records']};after={r['variant']:r for r in doc['records']}
        for c,a,r in self.items:
            key='video_'+c;record=after[key];self.assertEqual(record['model_sha256'],sha(a.path));views={v['view']:v for v in record['renders']}
            self.assertEqual(set(views),{'full','roof','entrada','sacadas','hero_vertical'})
            for v in record['renders']:
                self.assertEqual(sha(v['path']),v['sha256']);im=Image.open(v['path']);im.load();self.assertEqual(im.size,(576,1024) if v['view']=='hero_vertical' else (1200,760))
            for v in before[key]['renders']:
                for field in ('camera_xyz','target_xyz'):self.assertEqual(v[field],views[v['view']][field])


if __name__=='__main__':unittest.main(verbosity=2)
