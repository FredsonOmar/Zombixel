"""Synthetic controls and optional actual candidate audit; no engine required."""
import copy
import json
from pathlib import Path
import unittest
import numpy as np
import geometry as g


def box(x0,x1,y0,y1,z0,z1):
    v=np.array([[x0,y0,z0],[x1,y0,z0],[x1,y1,z0],[x0,y1,z0],[x0,y0,z1],[x1,y0,z1],[x1,y1,z1],[x0,y1,z1]],float)
    return v[[[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],[3,7,6],[3,6,2],[0,4,7],[0,7,3],[1,2,6],[1,6,5]]]


def roof():
    out=[]
    for x0,x1,y0,y1 in zip((-2,-1,0,1),(-1,0,1,2),(2,2.3,2.4,2.3),(2.3,2.4,2.3,2)):
        for d in (0,-.1):
            a,b,c,e=[x0,y0+d,-1.8],[x1,y1+d,-1.8],[x1,y1+d,1.8],[x0,y0+d,1.8]
            out.extend([[a,b,c],[a,c,e]])
    return np.asarray(out)


def fixture():
    m={'slab':box(-2.3,2.3,-.2,0,-2,2), 'roof':roof()}
    c={'tolerance':.012, 'slab':'slab','roof':'roof','posts':[], 'racks':[], 'roof_axis':0, 'rack_axis':2, 'roof_min_rise':.15, 'roof_min_thickness':.08}
    for i,(x,z) in enumerate(((-1.8,-1.4),(-1.8,1.4),(1.8,-1.4),(1.8,1.4))):
        name='post'+str(i); c['posts'].append(name); m[name]=box(x-.04,x+.04,0,1.96,z-.04,z+.04)
    for i,x in enumerate(np.linspace(-1.35,1.35,6)):
        name='rack'+str(i); c['racks'].append(name)
        m[name]=np.concatenate([box(x-.035,x+.035,0,.95,-.7,-.6),box(x-.035,x+.035,0,.95,.6,.7),box(x-.035,x+.035,.85,.95,-.7,.7)])
    return m,c


class AuditTests(unittest.TestCase):
    def bad(self,m,c,text):
        result=g.validate(m,c); self.assertFalse(result['ok'],result); self.assertTrue(any(text in e for e in result['errors']),result)
    def test_positive(self):
        m,c=fixture(); r=g.validate(m,c); self.assertTrue(r['ok'],r)
        self.assertEqual((len(r['measurements']['posts']),len(r['measurements']['racks']),len(r['measurements']['roof'])),(4,6,15))
    def test_missing_and_duplicate_components(self):
        m,c=fixture(); del m['rack0']; self.bad(m,c,'missing mesh rack0')
        m,c=fixture(); c['posts'][0]=c['posts'][1]; self.bad(m,c,'unique')
        m,c=fixture(); c['racks'].pop(); self.bad(m,c,'exactly four posts and six racks')
    def test_all_post_contacts(self):
        for name in fixture()[1]['posts']:
            with self.subTest(name=name):
                m,c=fixture(); m[name]=m[name]+[0,.1,0]; self.bad(m,c,'lost slab contact '+name)
                m,c=fixture(); m[name]=m[name]+[0,-.1,0]; self.bad(m,c,'lost roof support '+name)
    def test_all_rack_contacts_and_openings(self):
        for name in fixture()[1]['racks']:
            with self.subTest(name=name):
                m,c=fixture(); m[name]=m[name]+[0,.1,0]; self.bad(m,c,'lost slab contact '+name)
                m,c=fixture(); x=m[name][:,:,0].mean(); m[name]=np.concatenate([m[name],box(x-.035,x+.035,.2,.7,-.1,.1)]); self.bad(m,c,'rack opening/legs '+name)
                m,c=fixture(); m[name]=m[name][:24]; self.bad(m,c,'rack top/opening '+name)
    def test_flat_roof_and_zero_thickness(self):
        m,c=fixture(); m['roof']=box(-2,2,1.9,2,-1.8,1.8); self.bad(m,c,'roof curvature/rise')
        m,c=fixture(); m['roof']=m['roof'][::4]; self.bad(m,c,'roof thickness/coverage')
    def test_whole_assembly_filler_rejected(self):
        for name in fixture()[1]['racks']:
            for merged in (False, True):
                with self.subTest(name=name, merged=merged):
                    m,c=fixture(); lo,hi=g.bounds(m[name]); x=(lo[0]+hi[0])/2
                    # A thin panel facing through the rack is invisible to
                    # the old horizontal leg-parallel line tests.
                    panel=np.array([[[x,.1,-.4],[x,.75,-.4],[x,.75,.4]],
                                    [[x,.1,-.4],[x,.75,.4],[x,.1,.4]]])
                    if merged: m[name]=np.concatenate([m[name],panel])
                    else: m['unlisted filler']=panel
                    r=g.validate(m,c)
                    self.assertFalse(r['ok'],r)
                    self.assertIn('rack opening blocker '+name,r['errors'])
                    rack=next(v for v in r['measurements']['racks'] if v['name']==name)
                    self.assertTrue(any(b['node']==(name if merged else 'unlisted filler') for b in rack['blockers']))
    def test_distant_panel_is_not_a_blocker(self):
        m,c=fixture(); m['distant panel']=box(3,3.1,.1,.75,-.4,.4)
        result=g.validate(m,c); self.assertTrue(result['ok'],result)
    def test_blockers_with_swapped_horizontal_axes(self):
        m,c=fixture(); m={name:tri[:,:,[2,1,0]] for name,tri in m.items()}
        c['roof_axis']=2; c['rack_axis']=0
        self.assertTrue(g.validate(m,c)['ok'])
        lo,hi=g.bounds(m['rack0']); z=(lo[2]+hi[2])/2
        m['filler']=box(-.3,.3,.1,.75,z-.01,z+.01)
        self.bad(m,c,'rack opening blocker rack0')
    def test_hole_keeps_roof_bounds(self):
        m,c=fixture(); t=m['roof']; m['roof']=t[np.abs(t[:,:,0].mean(axis=1))>.5]; self.bad(m,c,'roof thickness/coverage')
    def test_slab_missing_triangles_not_bbox(self):
        m,c=fixture(); m['slab']=np.array([[[-2.3,0,-2],[2.3,0,-2],[-2.3,0,2]],[[-2.3,-.2,-2],[2.3,-.2,-2],[-2.3,-.2,2]]]); self.bad(m,c,'lost slab contact')
    def test_triangles_not_bbox(self):
        tri=np.array([[[0,0,0],[1,0,0],[0,0,1]]],float)
        self.assertEqual(g.hits(tri,.9,.9),[]); self.assertEqual(g.hits(tri,.1,.1),[0.])
    def test_actual_candidate_if_config_exists(self):
        model=g.ROOT/'assets/environment_3d/bicycle_parking_shelter/bicicletario_coberto.glb'
        config=g.ROOT/'output/bicycle-parking-shelter/geometry-config.json'
        if not model.is_file():
            model=g.ROOT/'output/bicycle-parking-shelter/candidate.glb'
        if not model.is_file() or not config.is_file():
            self.skipTest('candidate GLB and explicit geometry-config.json not both present')
        meshes=g.load_triangles(model); c=json.loads(config.read_text(encoding='utf8'))
        r=g.validate(meshes,c); self.assertTrue(r['ok'],r)
        for name in c['posts']+c['racks']:
            broken=dict(meshes); del broken[name]; self.bad(broken,c,'missing mesh '+name)
        broken=dict(meshes); name=c['roof']; tri=meshes[name]; lo,hi=g.bounds(tri); axis=c['roof_axis']; midpoint=(lo[axis]+hi[axis])/2
        broken[name]=tri[np.abs(tri[:,:,axis].mean(axis=1)-midpoint)>(hi[axis]-lo[axis])*.12]
        self.bad(broken,c,'roof thickness/coverage')

if __name__=='__main__': unittest.main(verbosity=2)
