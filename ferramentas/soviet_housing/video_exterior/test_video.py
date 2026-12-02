"""Required checks of final video exterior; no skipped missing-asset acceptance."""
import hashlib,importlib.util,io,json,sys,unittest
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(ROOT/'ferramentas/soviet_housing'),str(ROOT/'ferramentas/structure_completion_batch'),str(ROOT/'ferramentas')]
from validate import Audit
from tangent_check import audit_tangent_basis
from build_ak47_classic import cross,sub
OUT=ROOT/'output/soviet-housing-video-exterior'


def geometry(a,names):
    result=[]
    for mesh in a.doc['meshes']:
        if mesh['name'] not in names:continue
        for prim in mesh['primitives']:
            ps=a.accessor(prim['attributes']['POSITION'])[1];ids=[v[0] for v in a.accessor(prim['indices'])[1]]
            result.extend(tuple(ps[i] for i in ids[k:k+3]) for k in range(0,len(ids),3))
    return result


def ray(origin,direction,triangles):
    hits=[]
    for a,b,c in triangles:
        e1,e2=sub(b,a),sub(c,a);h=cross(direction,e2);d=sum(x*y for x,y in zip(e1,h))
        if abs(d)<1e-9:continue
        s=sub(origin,a);u=sum(x*y for x,y in zip(s,h))/d
        if u< -1e-7 or u>1+1e-7:continue
        q=cross(s,e1);v=sum(x*y for x,y in zip(direction,q))/d
        if v< -1e-7 or u+v>1+1e-7:continue
        t=sum(x*y for x,y in zip(e2,q))/d
        if t>1e-7:hits.append(t)
    return sorted(hits)


def shape(a,name):
    mesh=next(m for m in a.doc['meshes'] if m['name']==name)
    return [{key:a.accessor(p['attributes'][key])[1] for key in ('POSITION','NORMAL')}|{'indices':a.accessor(p['indices'])[1]} for p in mesh['primitives']]

def surface_vertices(a,name):
    # The revised exporter deindexes triangles. Compare authored surface vertices,
    # not their old quad-versus-triangle storage multiplicity.
    return {tuple(round(c,6) for c in (*position,*normal)) for primitive in shape(a,name) for position,normal in zip(primitive['POSITION'],primitive['NORMAL'])}


class VideoExteriorChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for condition in ('conservado','envelhecido'):
            p=ROOT/'assets/environment_3d/soviet_housing'/('bloco_baixo_video_'+condition+'.glb');a=Audit(p);report=a.run()
            if report['errors']:raise AssertionError(report['errors'])
            cls.items.append((condition,a,report))

    def test_claim_and_fourteen_previous_models(self):
        self.assertEqual(json.loads((OUT/'production-claim.json').read_text())['owner'],'soviet-housing-conversation-video-exterior')
        protected=json.loads((OUT/'protected-before.json').read_text());self.assertEqual(len(protected),14)
        for p,h in protected.items():self.assertEqual(hashlib.sha256(Path(p).read_bytes()).hexdigest(),h)

    def test_structure_maps_and_uv_derived_tangents(self):
        for _,a,r in self.items:
            self.assertEqual(a.stats['degenerate_triangles'],0)
            result=audit_tangent_basis(a);self.assertTrue(result['passed'],result)
            for source in a.doc['images']:
                im=Image.open(io.BytesIO(bytes(a.view(source['bufferView'])[0])));im.load();self.assertGreater(im.width,0)

    def test_architectural_base_and_existing_roof_preserved(self):
        for condition,a,_ in self.items:
            old=Audit(ROOT/'assets/environment_3d/soviet_housing'/('bloco_baixo_'+condition+'.glb'))
            self.assertEqual(old.run()['errors'],[])
            for name in ('roof_membrane','weathered_roof_metal','roof_service_render'):
                current,previous=surface_vertices(a,name),surface_vertices(old,name)
                if name=='weathered_roof_metal':
                    # New entrance fascia shares the roof finish, not the rooftop.
                    fascia=[c for c in a.doc['nodes'][0]['extras']['components'] if c['name']=='canopy_fascia']
                    added=current-previous
                    self.assertFalse(previous-current,('lost roof vertices',len(previous-current)))
                    self.assertTrue(all(any(all(abs(v[i]-c['center'][i])<=c['size'][i]/2+1e-5 for i in range(3)) for c in fascia) for v in added),('unexpected added roof geometry',len(added)))
                else:self.assertTrue(current==previous,(name,'added',len(current-previous),'removed',len(previous-current)))
            meta=a.doc['nodes'][0]['extras'];self.assertEqual((meta['floors'],meta['facade_bays'],meta['module_width'],meta['body_width'],meta['body_depth']),(5,18,3,54,9))

    def test_conditions_share_architecture_except_documented_paint_losses(self):
        a,b=[item[1] for item in self.items]
        names={m['name'] for m in a.doc['meshes']} & {m['name'] for m in b.doc['meshes']}
        for name in names-{'exposed_undercoat'}:self.assertEqual(shape(a,name),shape(b,name),name)
        self.assertEqual(a.doc['nodes'][0]['extras']['balcony_schedules'],b.doc['nodes'][0]['extras']['balcony_schedules'])

    def test_all_front_openings_clear_of_structural_wall(self):
        for _,a,_ in self.items:
            walls=geometry(a,{'exposed_aggregate_facade'})
            for bay in range(18):
                for floor in range(5):
                    x=-25.5+3*bay;y=.55+floor*2.7+1.5
                    self.assertFalse([t for t in ray((x,y,4.60),(0,0,-1),walls) if t<.48],(bay,floor))

    def test_steps_supported_and_threshold_reached(self):
        for _,a,_ in self.items:
            concrete=geometry(a,{'exposed_concrete'})
            for x in (-16.5,7.5,22.5):
                for z,height in ((5.66,.18),(5.32,.36),(4.98,.55),(4.485,.73)):
                    hits=ray((x,1.1,z),(0,-1,0),concrete);self.assertTrue(hits,(x,z))
                    self.assertAlmostEqual(1.1-hits[0],height,places=4)
                    bottom=ray((x,-.1,z),(0,1,0),concrete);self.assertTrue(bottom)
                    self.assertAlmostEqual(-.1+bottom[0],0,places=4)

    def test_flat_canopies_meet_real_teal_supports(self):
        for _,a,_ in self.items:
            concrete=geometry(a,{'exposed_concrete'});metal=geometry(a,{'blue_green_entrance_metal'})
            for x in (-16.5,7.5,22.5):
                for side in (-1,1):
                    xx=x+side*1.03
                    column=ray((xx,3.08,5.27),(0,-1,0),metal)
                    underside=ray((xx,2.9,5.27),(0,1,0),concrete)
                    self.assertTrue(column);self.assertTrue(underside)
                    self.assertAlmostEqual(3.08-column[0],3.02,places=4)
                    self.assertAlmostEqual(2.9+underside[0],3.02,places=4)
                    ground=ray((xx,-.1,5.27),(0,1,0),metal)
                    self.assertTrue(ground);self.assertAlmostEqual(-.1+ground[0],0,places=4)

    def test_open_balconies_have_real_guardrail_gaps(self):
        for _,a,_ in self.items:
            panels=geometry(a,{'timber_balcony_cladding','panel_0','panel_1','panel_2','panel_3','panel_4'})
            schedules=a.doc['nodes'][0]['extras']['balcony_schedules']
            for bay,states in schedules.items():
                for floor,state in enumerate(states,1):
                    if state!='open':continue
                    x=-25.5+int(bay)*3;y=.55+floor*2.7+.65
                    self.assertFalse([t for t in ray((x+.05,y,6),(0,0,-1),panels) if t<.6])
            self.assertTrue(geometry(a,{'timber_balcony_cladding'}))
            self.assertTrue(geometry(a,{'old_dark_window_frames'}))

    def test_final_render_records_and_matched_cameras(self):
        manifest=json.loads((OUT/'renders/manifest.json').read_text());rows={r['variant']:r for r in manifest['records']}
        for condition,a,_ in self.items:
            r=rows['video_'+condition];self.assertEqual(r['model_sha256'],hashlib.sha256(a.path.read_bytes()).hexdigest())
            self.assertEqual({v['view'] for v in r['renders']},{'full','roof','entrada','sacadas'})
            for view in r['renders']:
                p=Path(view['path']);self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),view['sha256']);image=Image.open(p);image.load()
        new={v['view']:v for v in rows['video_conservado']['renders']}
        for r in (rows['conservado'],rows['video_envelhecido']):
            for v in r['renders']:
                for key in ('camera_xyz','target_xyz'):self.assertEqual(v[key],new[v['view']][key])


if __name__=='__main__':unittest.main(verbosity=2)
