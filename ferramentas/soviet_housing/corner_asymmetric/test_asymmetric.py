"""Offline audit of the 42 x 18 asymmetric L. Run: python -B ferramentas/soviet_housing/corner_asymmetric/test_asymmetric.py

Ray tests sample mesh triangles, not a collision model or visual approval. Missing
GLBs skip asset checks explicitly; protected-file checks and helper tests still run.
"""
import hashlib
import importlib.util
import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'output/soviet-housing-corner-asymmetric'
ASSETS = ROOT / 'assets/environment_3d/soviet_housing'
PLAN = [(0, 0), (42, 0), (42, 9), (9, 9), (9, 18), (0, 18)]
CONDITIONS = ('conservado', 'envelhecido')
PATHS = [ASSETS / ('bloco_baixo_esquina_l_assimetrico_' + c + '.glb') for c in CONDITIONS]
sys.path[:0] = [str(ROOT / 'ferramentas/soviet_housing/corner_l'), str(ROOT / 'ferramentas/soviet_housing'), str(ROOT / 'ferramentas')]
from validate import Audit
spec = importlib.util.spec_from_file_location('corner_l_test_helpers', ROOT / 'ferramentas/soviet_housing/corner_l/test_corner.py')
corner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(corner)


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def tangent_errors(positions, normals, tangents, uvs, indices):
    """Derive T/B per triangle; report UV degeneracy and inconsistent bases."""
    errors = []
    for offset in range(0, len(indices), 3):
        ids = indices[offset:offset+3]
        if len(ids) != 3:
            errors.append((offset//3, 'incomplete triangle'))
            continue
        a, b, c = ids
        e1 = corner.sub(positions[b], positions[a]); e2 = corner.sub(positions[c], positions[a])
        du1, dv1 = (uvs[b][i]-uvs[a][i] for i in range(2))
        du2, dv2 = (uvs[c][i]-uvs[a][i] for i in range(2))
        det = du1*dv2-du2*dv1
        if abs(det) < 1e-12:
            errors.append((offset//3, 'degenerate UV'))
            continue
        t = tuple((dv2*e1[i]-dv1*e2[i])/det for i in range(3))
        bitan = tuple((-du2*e1[i]+du1*e2[i])/det for i in range(3))
        for idx in ids:
            n, tangent = normals[idx], tangents[idx]
            if not all(math.isfinite(v) for v in (*n, *tangent)):
                errors.append((offset//3, 'non-finite basis')); continue
            if abs(dot(n,n)-1) > 1e-4 or abs(dot(tangent[:3],tangent[:3])-1) > 1e-4 or abs(dot(n,tangent[:3])) > 1e-4 or tangent[3] not in (-1,1):
                errors.append((offset//3, 'non-orthonormal basis')); continue
            projected = tuple(t[i] - n[i]*dot(n,t) for i in range(3))
            length = math.sqrt(dot(projected,projected))
            if length < 1e-12 or dot(projected,tangent[:3])/length < 0.999:
                errors.append((offset//3, 'UV tangent direction')); continue
            handedness = dot(corner.cross(n,tangent[:3]),bitan)*tangent[3]
            if handedness <= 1e-12:
                errors.append((offset//3, 'UV handedness'))
    return errors


class IndependentChecks(unittest.TestCase):
    def test_claim_and_protected_hashes(self):
        claim = json.loads((OUT/'production-claim.json').read_text(encoding='utf-8'))
        self.assertEqual(claim['owner'], 'soviet-housing-conversation-corner-asymmetric')
        self.assertEqual(set(claim['models']), {p.name for p in PATHS})
        protected = json.loads((OUT/'protected-before.json').read_text(encoding='utf-8'))
        self.assertTrue(protected, 'empty protected baseline')
        for name, digest in protected.items():
            with self.subTest(path=name):
                self.assertEqual(hashlib.sha256(Path(name).read_bytes()).hexdigest(), digest)

    def test_uv_basis_helper_detects_wrong_sign_and_degenerate_uv(self):
        p = [(0,0,0),(1,0,0),(0,1,0)]; n = [(0,0,1)]*3
        uv = [(0,0),(1,0),(0,1)]; tangent = [(1,0,0,1)]*3
        self.assertEqual(tangent_errors(p,n,tangent,uv,[0,1,2]), [])
        self.assertTrue(tangent_errors(p,n,[(1,0,0,-1)]*3,uv,[0,1,2]))
        self.assertTrue(tangent_errors(p,n,tangent,[(0,0)]*3,[0,1,2]))
        self.assertTrue(tangent_errors(p,n,[(0,1,0,1)]*3,uv,[0,1,2]))


class AsymmetricAssets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        missing = [str(p) for p in PATHS if not p.is_file()]
        if missing:
            raise unittest.SkipTest('GLBs unavailable: ' + ', '.join(missing))
        cls.items = []
        for condition, path in zip(CONDITIONS, PATHS):
            audit = Audit(path); result = audit.run()
            if result['errors']:
                raise AssertionError(f'{condition}: {result["errors"]}')
            cls.items.append((condition, audit, result))

    def test_plan_and_geometry_assumptions(self):
        for condition,audit,result in self.items:
            self.assertGreater(result['statistics']['triangles'], 0, condition)
            self.assertEqual(result['statistics']['degenerate_triangles'], 0)
            meta = audit.doc['nodes'][0]['extras']
            self.assertEqual([tuple(p) for p in meta['plan']], PLAN)
            self.assertEqual(meta['floors'], 5); self.assertEqual(meta['module'], 3)
            self.assertEqual(meta['arm_depth'], 9); self.assertFalse(meta['interiors'])
            # corner_l helper reads mesh-local points; reject unhandled transforms/instancing.
            meshes = []
            for node in audit.doc['nodes']:
                self.assertNotIn('matrix', node)
                self.assertEqual(node.get('translation', [0,0,0]), [0,0,0])
                self.assertEqual(node.get('rotation', [0,0,0,1]), [0,0,0,1])
                self.assertEqual(node.get('scale', [1,1,1]), [1,1,1])
                if 'mesh' in node: meshes.append(node['mesh'])
            self.assertEqual(sorted(meshes), list(range(len(audit.doc['meshes']))))

    def test_conditions_share_geometry(self):
        a, b = self.items[0][1], self.items[1][1]
        self.assertEqual(len(a.doc['meshes']), len(b.doc['meshes']))
        for ma,mb in zip(a.doc['meshes'], b.doc['meshes']):
            self.assertEqual(len(ma['primitives']), len(mb['primitives']))
            for pa,pb in zip(ma['primitives'],mb['primitives']):
                self.assertEqual(pa.get('mode',4),pb.get('mode',4))
                for key in ('POSITION','NORMAL','TEXCOORD_0','TANGENT'):
                    self.assertEqual(a.accessor(pa['attributes'][key])[1], b.accessor(pb['attributes'][key])[1], key)
                self.assertEqual(a.accessor(pa['indices'])[1],b.accessor(pb['indices'])[1])
        self.assertNotEqual(a.path.read_bytes(),b.path.read_bytes())

    def test_uv_derived_tangents(self):
        for condition,audit,_ in self.items:
            for mesh in audit.doc['meshes']:
                for prim in mesh['primitives']:
                    self.assertEqual(prim.get('mode',4),4)
                    attr = prim['attributes']
                    arrays = [audit.accessor(attr[k])[1] for k in ('POSITION','NORMAL','TANGENT','TEXCOORD_0')]
                    self.assertTrue(all(len(a)==len(arrays[0]) for a in arrays))
                    indices = [x[0] for x in audit.accessor(prim['indices'])[1]]
                    errors = tangent_errors(*arrays, indices)
                    self.assertFalse(errors, (condition,mesh.get('name'),len(errors),errors[:10]))

    def test_real_wall_openings_and_corner_closure(self):
        for condition,audit,_ in self.items:
            name = ('preserved' if condition=='conservado' else 'aged') + '_mineral_render'
            wall = corner.triangles(audit,{name}); self.assertTrue(wall, name)
            meta = audit.doc['nodes'][0]['extras']
            openings = meta['openings']; self.assertTrue(openings)
            self.assertEqual({o['floor'] for o in openings},set(range(5)))
            self.assertEqual({o['edge'] for o in openings},set(range(6)))
            for edge,(p0,p1) in enumerate(zip(PLAN,PLAN[1:]+PLAN[:1])):
                dx,dz = p1[0]-p0[0],p1[1]-p0[1]; length = abs(dx)+abs(dz)
                ux,uz = dx/length,dz/length; nx,nz = uz,-ux
                for t in (.012,.18,.40,length-.40,length-.18,length-.012):
                    x,z = p0[0]+ux*t,p0[1]+uz*t
                    hits = corner.distances((x+nx*.8,3.15,z+nz*.8),(-nx,0,-nz),wall)
                    self.assertTrue(hits,(condition,edge,t)); self.assertLess(hits[0],1.0)
                records = [o for o in openings if o['edge']==edge]
                self.assertEqual(len(records), round(length/3)*5)
                for o in records:
                    t = o['bay']*3+1.5; y = (o['low']+o['high'])/2
                    x,z = p0[0]+ux*t,p0[1]+uz*t
                    hits = corner.distances((x+nx*.1,y,z+nz*.1),(-nx,0,-nz),wall)
                    self.assertFalse([h for h in hits if h < .48], (condition,edge,o,hits[:3]))

    def test_roof_and_open_courtyard(self):
        for condition,audit,_ in self.items:
            roof = corner.triangles(audit,{'roof_membrane'}); self.assertTrue(roof)
            deck = [tri for tri in roof if all(p[1] <= 14.277 for p in tri)]
            for x,z in ((1,1),(20,4),(41,7),(4,15),(8.8,9.2),(9.2,8.8)):
                hits = corner.distances((x,16,z),(0,-1,0),deck)
                self.assertTrue(hits,(condition,x,z)); self.assertAlmostEqual(16-hits[0],14.276,places=4)
            for x,z in ((9.2,9.2),(12,12),(20,15),(40,15),(43,5),(-1,5)):
                self.assertFalse(corner.distances((x,16,z),(0,-1,0),roof),(condition,x,z))
            housings = corner.triangles(audit,{'roof_service_render'}); self.assertTrue(housings)
            for tri in housings:
                for x,y,z in tri:
                    self.assertTrue((0<=x<=42 and 0<=z<=9) or (0<=x<=9 and 9<=z<=18),(x,y,z))
                    self.assertGreaterEqual(y,14.275)
            panels = corner.triangles(audit,{'balcony_mineral_panels'}); self.assertTrue(panels)
            for tri in panels:
                for x,y,z in tri:
                    self.assertFalse(12<x<40 and 12<z<17,(condition,x,y,z))


if __name__ == '__main__':
    unittest.main(verbosity=2)
