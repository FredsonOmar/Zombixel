"""153 negative-pore geometry and frozen connected macro/appearance-target checks."""
from pathlib import Path
from functools import lru_cache
import copy,hashlib,io,json,math,runpy,sys,unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];T=Path(__file__).parent;OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment153';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();RED='--baseline' in sys.argv
saved=sys.argv[:];sys.argv=[sys.argv[0]]
try:legacy=runpy.run_path(str(T/'test_compound149.py'));h=legacy['h']
finally:sys.argv=saved
rd=runpy.run_path(str(T/'build_bulb81.py'))['read']


def attr(a,key):return np.asarray(a.accessor(a.doc['meshes'][0]['primitives'][0]['attributes'][key])[1])


@lru_cache(None)
def pair():
    c=json.loads((OUT/'claim.json').read_text());c.update(json.loads((OUT/'porous-trial153.json').read_text()));a=h.Audit(Path(c['source_model']));q=a.run();assert not q['errors'],q['errors']
    if RED:return a,a,c,None
    m=json.loads((OUT/'sample/manifest.json').read_text());b=h.Audit(Path(m['path']));q=b.run();assert not q['errors'],q['errors'];return a,b,c,m


class Porous153(unittest.TestCase):
    def test_geometry_changes_not_only_material(self):
        a,b,c,m=pair();old,new=attr(a,'POSITION'),attr(b,'POSITION');delta=new[:,2].astype(float)-old[:,2];self.assertGreater(float(abs(delta).max()),.0001);self.assertLess(float(abs(delta).max()),.004);self.assertLessEqual(float(delta.max()),0.);self.assertGreater(np.count_nonzero(delta),1500);self.assertTrue(np.array_equal(old[:,:2],new[:,:2]));self.assertTrue(np.array_equal(a.accessor(a.doc['meshes'][0]['primitives'][0]['indices'])[1],b.accessor(b.doc['meshes'][0]['primitives'][0]['indices'])[1]))
        for key in ('TEXCOORD_0','TEXCOORD_1','TEXCOORD_2','TEXCOORD_3'):self.assertTrue(np.array_equal(attr(a,key),attr(b,key)))

    def test_frozen_macro_substrate_and_composition(self):
        _,b,c,m=pair()
        with np.load(c['source_fields'],allow_pickle=False) as f:source={k:f[k].copy() for k in ('candidate','substrate','macro','height')}
        with np.load(m['fields'],allow_pickle=False) as f:data={k:f[k].copy() for k in f.files}
        for key in ('substrate','macro','height'):self.assertTrue(np.array_equal(source[key],data[key]));self.assertEqual(source[key].dtype,data[key].dtype)
        self.assertTrue(np.array_equal(source['candidate'],data['source']));self.assertTrue(np.array_equal(data['source'][:,:,:2],data['candidate'][:,:,:2]));fine=.45*(data['height'].astype(float)-(4.5+data['substrate'].astype(float)));self.assertTrue(np.array_equal(fine,data['fine']));expected=(data['source'][:,:,2].astype(float)+data['boundary']*((.22-1)*fine-data['pores'])).astype('<f4');self.assertTrue(np.array_equal(expected,data['candidate'][:,:,2]));self.assertTrue(np.array_equal(data['source'][[0,-1]],data['candidate'][[0,-1]]));self.assertTrue(np.array_equal(data['source'][:,[0,-1]],data['candidate'][:,[0,-1]]));self.assertGreater(np.count_nonzero(data['pores']),500);self.assertGreater(float(data['pores'].max()),.0001);self.assertLessEqual(float(data['pores'].max()),.00048)
        p=attr(b,'POSITION');i=np.rint((p[:,:2].astype(float)-[8.474,4.674])/.000375).astype(int);self.assertTrue(np.array_equal(p,data['candidate'][i[:,1],i[:,0]]))

    def test_independent_negative_pore_witnesses(self):
        _,_,c,m=pair();rows=json.loads(Path(m['records']).read_text());self.assertEqual(len(rows),4800);centers=np.array([row['center'] for row in rows]);extent=np.max(np.array([row['radii'] for row in rows]),axis=1)*2
        with np.load(m['fields'],allow_pickle=False) as f:pores=f['pores'];source=f['source']
        for iy,ix in [(0,0),(160,160),(320,320),*[(int(a),int(b)) for a,b in np.random.default_rng(153032).integers(0,321,(253,2))]]:
            x,y=source[iy,ix,:2].astype(float);ids=np.flatnonzero(np.all(abs(centers-[x,y])<=extent[:,None],axis=1));depth=0.
            for ri in ids:
                row=rows[ri];dx=x-row['center'][0];dy=y-row['center'][1];si,co=math.sin(row['angle']),math.cos(row['angle']);u=(co*dx+si*dy)/row['radii'][0];v=(-si*dx+co*dy)/row['radii'][1];distance=max((u*math.cos(a)+v*math.sin(a))/den for a,den in zip(row['phases'],row['denominators']));depth=max(depth,row['depth']*max(1-distance**2,0)**1.4)
            self.assertLess(abs(float(pores[iy,ix])-depth),2e-12)

    def test_document_and_binary_outside_geometry_unchanged(self):
        a,b,c,m=pair();od,ob=rd(c['source_model']);nd,nb=rd(m['path']);d=copy.deepcopy(nd);rec=d['asset']['extras'].pop('porous153');self.assertEqual(rec['primary_reference_sha256'],c['primary_reference_sha256']);self.assertEqual(rec['trial_sha256'],sha(OUT/'porous-trial153.json'));data=bytearray(nb)
        for key in ('POSITION','NORMAL','TANGENT'):
            ai=od['meshes'][0]['primitives'][0]['attributes'][key];d['accessors'][ai]=od['accessors'][ai];view=od['bufferViews'][od['accessors'][ai]['bufferView']];offset=view.get('byteOffset',0)+od['accessors'][ai].get('byteOffset',0);data[offset:offset+view['byteLength']]=ob[offset:offset+view['byteLength']]
        self.assertEqual(d,od);self.assertEqual(bytes(data),ob);self.assertEqual(b.stats['triangles'],204800);self.assertEqual(b.stats['degenerate_triangles'],0)
        for im in nd['images']:
            view=nd['bufferViews'][im['bufferView']];offset=view.get('byteOffset',0)
            with Image.open(io.BytesIO(nb[offset:offset+view['byteLength']])) as image:image.load()

    def test_current_reference_frozen_sources_and_selected_variants(self):
        _,_,c,m=pair();target=json.loads(Path(c['target_record']).read_text());self.assertEqual(c['primary_reference_sha256'],target['primary_appearance']['sha256']);self.assertEqual(c['primary_reference_sha256'],'3a023a2ea3297ac7f9a94248ec14097a70b66ad9998a0df22270b43b1b1f6497');self.assertEqual(sha(c['target_record']),c['target_record_sha256']);self.assertEqual(sha(c['selected_registry']),c['selected_registry_sha256'])
        for p,v in c['frozen_inputs'].items():self.assertEqual(sha(p),v,p)
        for p,v in c['protected_models'].items():self.assertEqual(sha(p),v,p)
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),c['STOP_sha256'])
        for key,path in [('generator_sha256',T/'build_porous153.py'),('surface_sha256',T/'surface_porous153.py'),('claim_sha256',OUT/'claim.json'),('trial_config_sha256',OUT/'porous-trial153.json'),('fields_sha256',Path(m['fields'])),('records_sha256',Path(m['records'])),('sha256',Path(m['path']))]:self.assertEqual(sha(path),m[key])

    def test_native_same151scene_and_material_consumption(self):
        _,_,c,m=pair();old=json.loads(Path(c['source_capture']).read_text());folder=OUT/'capture-after';cap=json.loads((folder/'manifest.json').read_text());probe=json.loads((folder/'probes153.json').read_text());self.assertEqual(cap['scene'],old['scene']);self.assertEqual(cap['model_sha256'],m['sha256']);self.assertEqual(cap['adapter_sha256'],sha(T/'render_porous153.py'));self.assertEqual(sha(cap['render']),cap['render_sha256']);self.assertEqual(probe['polygons'],204800);self.assertEqual(probe['normal_UV'],'UVMap.003');self.assertEqual(probe['normal_color_space'],'Non-Color');self.assertEqual(probe['normal_dimensions'],[1024,1024]);self.assertAlmostEqual(probe['normal_strength'],1.65,delta=1e-6);self.assertTrue(probe['whole_bounding_box_inside_frame'])
        with Image.open(cap['render']) as image:image.load();self.assertEqual(image.size,(800,800))


frame_test=legacy['Compound149'].test_indexed_normal_tangent_basis_both_cases;frame_test.__globals__['pair']=pair;Porous153.test_indexed_frames_both_cases=frame_test
if __name__=='__main__':
    names=['test_geometry_changes_not_only_material'] if RED else [n for n in unittest.defaultTestLoader.getTestCaseNames(Porous153) if not ('--resources' in sys.argv and 'native_same' in n)];sys.exit(not unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(Porous153(n) for n in names)).wasSuccessful())
