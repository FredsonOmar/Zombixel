"""Exported L-study tests: resource validity, real corner closure and open court."""
import hashlib
import io
import json
import math
import sys
import unittest
from pathlib import Path
from PIL import Image,ImageChops
ROOT=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(Path(__file__).resolve().parent),str(ROOT/'ferramentas/soviet_housing'),str(ROOT/'ferramentas')]
from validate import Audit
from build_ak47_classic import cross,sub
from build import PLAN
OUT=ROOT/'output/soviet-housing-corner'


def triangles(audit,names):
    result=[]
    for mesh in audit.doc['meshes']:
        if mesh['name'] not in names:continue
        for prim in mesh['primitives']:
            points=audit.accessor(prim['attributes']['POSITION'])[1]
            indices=[i[0] for i in audit.accessor(prim['indices'])[1]]
            result.extend(tuple(points[i] for i in indices[j:j+3]) for j in range(0,len(indices),3))
    return result


def hit(origin,direction,triangle):
    a,b,c=triangle;e1=sub(b,a);e2=sub(c,a);h=cross(direction,e2)
    det=sum(x*y for x,y in zip(e1,h))
    if abs(det)<1e-9:return None
    s=sub(origin,a);u=sum(x*y for x,y in zip(s,h))/det
    if not -1e-7<=u<=1+1e-7:return None
    q=cross(s,e1);v=sum(x*y for x,y in zip(direction,q))/det
    if v< -1e-7 or u+v>1+1e-7:return None
    t=sum(x*y for x,y in zip(e2,q))/det
    return t if t>1e-7 else None


def distances(origin,direction,geometry):
    return sorted(t for triangle in geometry if (t:=hit(origin,direction,triangle)) is not None)


class CornerChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for condition in ('conservado','envelhecido'):
            path=ROOT/'assets/environment_3d/soviet_housing'/('bloco_baixo_esquina_l_'+condition+'.glb')
            audit=Audit(path);result=audit.run();cls.items.append((condition,audit,result))

    def test_prior_assets_and_owner_unchanged(self):
        for name,digest in json.loads((OUT/'protected-before.json').read_text()).items():
            self.assertEqual(hashlib.sha256(Path(name).read_bytes()).hexdigest(),digest)
        claim=json.loads((OUT/'production-claim.json').read_text())
        self.assertEqual(claim['owner'],'soviet-housing-conversation-corner-l')

    def test_geometry_images_and_tangents(self):
        for condition,audit,result in self.items:
            self.assertEqual(result['errors'],[],condition)
            self.assertEqual(audit.stats['degenerate_triangles'],0)
            for source in audit.doc['images']:
                image=Image.open(io.BytesIO(bytes(audit.view(source['bufferView'])[0])));image.load()
                self.assertGreater(image.width*image.height,0)
            for mesh in audit.doc['meshes']:
                for p in mesh['primitives']:
                    normal=audit.accessor(p['attributes']['NORMAL'])[1];tangent=audit.accessor(p['attributes']['TANGENT'])[1]
                    self.assertEqual(len(normal),len(tangent))
                    for n,t in zip(normal,tangent):
                        self.assertTrue(all(math.isfinite(c) for c in t))
                        self.assertAlmostEqual(sum(t[i]**2 for i in range(3)),1,places=5)
                        self.assertAlmostEqual(sum(n[i]*t[i] for i in range(3)),0,places=5)
                        self.assertIn(t[3],(-1,1))

    def test_two_conditions_same_architecture_different_material(self):
        _,a,_=self.items[0];_,b,_=self.items[1]
        self.assertEqual(len(a.doc['meshes']),len(b.doc['meshes']))
        for ma,mb in zip(a.doc['meshes'],b.doc['meshes']):
            for pa,pb in zip(ma['primitives'],mb['primitives']):
                for key in ('POSITION','NORMAL','TEXCOORD_0','TANGENT'):
                    self.assertEqual(a.accessor(pa['attributes'][key])[1],b.accessor(pb['attributes'][key])[1])
                self.assertEqual(a.accessor(pa['indices'])[1],b.accessor(pb['indices'])[1])
        self.assertNotEqual(a.path.read_bytes(),b.path.read_bytes())

    def test_roof_l_footprint_has_no_courtyard_cap(self):
        for _,audit,_ in self.items:
            geo=triangles(audit,{'roof_membrane'})
            # Service-housing caps share the membrane material but are not the deck.
            deck=[triangle for triangle in geo if all(p[1]<=14.277 for p in triangle)]
            for x,z in ((1,1),(15,4),(29,7),(4,15),(4,25),(8.8,8.8),(8.8,9.2),(9.2,8.8)):
                found=distances((x,16,z),(0,-1,0),deck)
                self.assertTrue(found,(x,z))
                self.assertAlmostEqual(16-found[0],14.276,places=4)
            for x,z in ((9.2,9.2),(12,12),(15,15),(25,25),(31,5),(-1,5)):
                self.assertFalse(distances((x,16,z),(0,-1,0),geo),(x,z))

    def test_real_wall_corner_closure(self):
        for condition,audit,_ in self.items:
            geo=triangles(audit,{condition.replace('conservado','preserved').replace('envelhecido','aged')+'_mineral_render'})
            for p0,p1 in zip(PLAN,PLAN[1:]+PLAN[:1]):
                dx,dz=p1[0]-p0[0],p1[1]-p0[1];length=abs(dx)+abs(dz);ux,uz=dx/length,dz/length;nx,nz=uz,-ux
                for t in (.012,.18,.40,length-.40,length-.18,length-.012):
                    x,z=p0[0]+ux*t,p0[1]+uz*t
                    found=distances((x+nx*.8,3.15,z+nz*.8),(-nx,0,-nz),geo)
                    self.assertTrue(found,(condition,p0,p1,t))
                    self.assertLess(found[0],1.0,(condition,p0,p1,t,found[0]))

    def test_balconies_exist_on_both_inner_wings_and_keep_court_open(self):
        for _,audit,_ in self.items:
            meta=audit.doc['nodes'][0]['extras']
            self.assertEqual(meta['floors'],5)
            self.assertEqual({b['floor'] for b in meta['balconies']},{0,1,2,3,4})
            self.assertTrue({2,3}.issubset({b['edge'] for b in meta['balconies']}))
            geo=triangles(audit,{'balcony_mineral_panels'})
            self.assertTrue(distances((13.5,3.9,12),(0,0,-1),geo))
            self.assertTrue(distances((12,3.9,13.5),(-1,0,0),geo))
            for tri in geo:
                for p in tri:self.assertFalse(12<p[0]<28 and 12<p[2]<25)

    def test_roof_service_housings_supported_inside_footprint(self):
        for _,audit,_ in self.items:
            geo=triangles(audit,{'roof_service_render'})
            self.assertTrue(geo)
            for tri in geo:
                for x,y,z in tri:
                    self.assertTrue((0<=x<=30 and 0<=z<=9) or (0<=x<=9 and 9<=z<=27),(x,y,z))
                    self.assertGreaterEqual(y,14.275)
            self.assertEqual(audit.doc['nodes'][0]['extras']['roof_service_housings'],2)

    def test_eight_reimported_renders_bound_to_models_and_framed(self):
        for condition,audit,_ in self.items:
            record=json.loads((OUT/('render-'+condition+'.json')).read_text())
            self.assertEqual(record['model_sha256'],hashlib.sha256(audit.path.read_bytes()).hexdigest())
            self.assertEqual({r['view'] for r in record['renders']},{'frente','traseira','cobertura','cobertura_detalhe'})
            self.assertEqual(len(record['renders']),4)
            for row in record['renders']:
                p=Path(row['path']);self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),row['sha256'])
                image=Image.open(p);image.load();self.assertEqual(image.size,(1600,820))
                if row['view']!='cobertura_detalhe':self.assertTrue(row['whole_model_in_frame'])


if __name__=='__main__':unittest.main(verbosity=2)
