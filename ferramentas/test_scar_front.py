"""Front silhouette/attachment regression and preservation, not real mechanics."""
import hashlib
import json
from pathlib import Path
import unittest
from test_scar_assets import load_glb, values, tracks, ROOT

class ScarFrontTests(unittest.TestCase):
    def test_front_support_is_connected_and_old_floating_foot_removed(self):
        doc,data=load_glb()
        nodes={n['name']:n for n in doc['nodes']}
        self.assertNotIn('Sight_base_579',nodes,'Old floating front sight foot')
        self.assertNotIn('Front_collar',nodes,'Old plain light-coloured cylinder')
        required=['Front_contoured_housing','Front_sight_pedestal','Front_sight_cross_pin','Front_sight_upright','Front_short_shoulder','Exposed_barrel']
        self.assertTrue(set(required)<=nodes.keys())
        def bounds(name):
            primitive=doc['meshes'][nodes[name]['mesh']]['primitives'][0]
            points=values(doc,data,primitive['attributes']['POSITION'])
            return [[min(p[k] for p in points),max(p[k] for p in points)] for k in range(3)]
        for a,b in zip(required[:4],required[1:4]):
            aa,bb=bounds(a),bounds(b)
            self.assertTrue(all(min(x[1],y[1])-max(x[0],y[0])>=-1e-6 for x,y in zip(aa,bb)),(a,b,'detached'))
        aa,bb=bounds('Front_short_shoulder'),bounds('Exposed_barrel')
        self.assertTrue(all(min(x[1],y[1])-max(x[0],y[0])>=-1e-6 for x,y in zip(aa,bb)))

    def test_front_and_unrelated_geometry_preserved_after_magazine_fix(self):
        old_doc,old_data=load_glb(ROOT/'output/scar-reference/prior-magazine-correction/scar_reference_animated.glb')
        doc,data=load_glb()
        def mesh_signatures(d,b):
            out={}
            for mesh in d['meshes']:
                out[mesh['name']]=[(tuple((k,values(d,b,v)) for k,v in sorted(p['attributes'].items())),values(d,b,p['indices']),d['materials'][p['material']]['name']) for p in mesh['primitives']]
            return out
        old,new=mesh_signatures(old_doc,old_data),mesh_signatures(doc,data)
        allowed={name for name in old if name.startswith('Magazine_')}|{'Lower_receiver_moulding'}
        for name in old.keys()-allowed:
            self.assertIn(name,new)
            self.assertEqual(old[name],new[name],name)
        self.assertEqual(old_doc['materials'],doc['materials'][:len(old_doc['materials'])])
        for animation in old_doc['animations']:
            a=tracks(old_doc,old_data,animation['name']);b=tracks(doc,data,animation['name'])
            if animation['name']=='reload':
                for path in ('translation','rotation'):
                    del a['MagazineModule',path];del b['MagazineModule',path]
            self.assertEqual(a,b)

if __name__=='__main__':unittest.main(verbosity=2)
