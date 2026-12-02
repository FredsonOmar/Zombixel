"""Resource and exported support checks, not gameplay/certification."""
from pathlib import Path
import hashlib
import importlib.util
import json
import math
import struct
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output/loading-dock'
MODEL=ROOT/'assets/environment_3d/loading_dock/plataforma_carga.glb'
spec=importlib.util.spec_from_file_location('_dock_glb_audit',ROOT/'ferramentas/hospital_corridors/validate.py')
audit=importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def geometry():
    reader=audit.Audit(MODEL)
    result={}
    def visit(index,parent):
        node=reader.doc['nodes'][index]
        if 'matrix' in node:
            values=node['matrix']
            local=[[values[c*4+r] for c in range(4)] for r in range(4)]
        else:
            x,y,z,w=node.get('rotation',[0,0,0,1])
            scale=node.get('scale',[1,1,1])
            rotation=[[1-2*y*y-2*z*z,2*x*y-2*z*w,2*x*z+2*y*w],[2*x*y+2*z*w,1-2*x*x-2*z*z,2*y*z-2*x*w],[2*x*z-2*y*w,2*y*z+2*x*w,1-2*x*x-2*y*y]]
            t=node.get('translation',[0,0,0])
            local=[[rotation[r][c]*scale[c] for c in range(3)]+[t[r]] for r in range(3)]+[[0,0,0,1]]
        matrix=[[sum(parent[r][k]*local[k][c] for k in range(4)) for c in range(4)] for r in range(4)]
        if 'mesh' in node:
            points=[]
            for primitive in reader.doc['meshes'][node['mesh']]['primitives']:
                for p in reader.accessor(primitive['attributes']['POSITION']):
                    v=[sum(matrix[r][c]*(list(p)+[1])[c] for c in range(4)) for r in range(3)]
                    # GLB Y up -> authoring Z up.
                    points.append((v[0],-v[2],v[1]))
            result[node['name']]=([min(v[i] for v in points) for i in range(3)],[max(v[i] for v in points) for i in range(3)])
        for child in node.get('children',[]):
            visit(child,matrix)
    identity=[[float(r==c) for c in range(4)] for r in range(4)]
    for node in reader.doc['scenes'][reader.doc.get('scene',0)]['nodes']:
        visit(node,identity)
    return reader,result


class LoadingDockChecks(unittest.TestCase):
    def test_integrity(self):
        result=audit.Audit(MODEL).run()
        self.assertEqual(result['errors'],[])
        self.assertEqual(result['metrics']['degenerate_triangles'],0)
        self.assertEqual(len(result['metrics']['images']),3)
        self.assertTrue(all(i['decoded'] for i in result['metrics']['images']))
        (OUT/'validation.json').write_text(json.dumps(result,indent=2),encoding='utf-8')

    def test_inventory_sources_and_prior_models(self):
        meta=json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf-8'))
        result=audit.Audit(MODEL).run()
        self.assertEqual(hashlib.sha256(MODEL.read_bytes()).hexdigest(),meta['sha256'])
        for key in ('meshes','triangles'):
            self.assertEqual(meta[key],result['metrics'][key])
        for source in meta['sources']:
            self.assertEqual(source['sha256'],hashlib.sha256((ROOT/source['path']).read_bytes()).hexdigest())
        for path,digest in json.loads((OUT/'protected-baseline.json').read_text()).items():
            self.assertEqual(digest,hashlib.sha256((ROOT/path).read_bytes()).hexdigest())
        owner=json.loads((ROOT/'ferramentas/loading_dock/ownership.json').read_text())
        self.assertEqual(owner['owner'],meta['owner'])
        self.assertFalse(meta['visual_approval'])

    def test_surface_attributes(self):
        doc,_,_=audit.load_glb(MODEL)
        for mesh in doc['meshes']:
            for primitive in mesh['primitives']:
                self.assertTrue({'POSITION','NORMAL','TANGENT','TEXCOORD_0'}<=primitive['attributes'].keys(),mesh['name'])

    def test_actual_uv_tangent_basis(self):
        spec=importlib.util.spec_from_file_location('_dock_basis',ROOT/'ferramentas/loading_dock/check_tangent_basis.py')
        module=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        result=module.check(MODEL)
        self.assertGreater(result['checked_corner_samples'],0)
        self.assertEqual(result['wrong_t_direction'],0)
        self.assertEqual(result['wrong_w_sign'],0)
        self.assertEqual(result['degenerate_uv_triangles'],0)
        (OUT/'tangent-basis.json').write_text(json.dumps(result,indent=2),encoding='utf-8')

    def test_tangent_verifier_controls(self):
        spec=importlib.util.spec_from_file_location('_dock_basis_controls',ROOT/'ferramentas/loading_dock/check_tangent_basis.py')
        module=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        scratch=Path('C:/Users/Freds/AppData/Local/hermes/cache/scratch')
        def control(path,uv,tangent):
            data=bytearray(); views=[]; accessors=[]
            for values,kind in [([(0,0,0),(1,0,0),(0,1,0)],'VEC3'), ([(0,0,1)]*3,'VEC3'),(uv,'VEC2'),([tangent]*3,'VEC4'),([(0,),(1,),(2,)],'SCALAR')]:
                start=len(data)
                width=len(values[0]); integer=kind=='SCALAR'
                for row in values: data.extend(struct.pack('<'+('I' if integer else 'f')*width,*row))
                views.append({'buffer':0,'byteOffset':start,'byteLength':len(data)-start})
                accessors.append({'bufferView':len(views)-1,'componentType':5125 if integer else 5126,'count':len(values),'type':kind})
            doc={'asset':{'version':'2.0'},'buffers':[{'byteLength':len(data)}],'bufferViews':views,'accessors':accessors,'meshes':[{'primitives':[{'attributes':{'POSITION':0,'NORMAL':1,'TEXCOORD_0':2,'TANGENT':3},'indices':4}]}],'nodes':[{'name':'control','mesh':0}]}
            encoded=json.dumps(doc).encode();encoded+=b' '*((-len(encoded))%4)
            path.write_bytes(struct.pack('<4sII',b'glTF',2,28+len(encoded)+len(data))+struct.pack('<I4s',len(encoded),b'JSON')+encoded+struct.pack('<I4s',len(data),b'BIN\x00')+data)
            return module.check(path)
        with tempfile.TemporaryDirectory(prefix='dock-basis-',dir=scratch) as directory:
            path=Path(directory)/'control.glb'
            good=control(path,[(0,0),(1,0),(0,1)],(1,0,0,1))
            self.assertEqual((good['wrong_t_direction'],good['wrong_w_sign'],good['degenerate_uv_triangles']),(0,0,0))
            self.assertGreater(control(path,[(0,0),(1,0),(0,1)],(1,0,0,-1))['wrong_w_sign'],0)
            self.assertGreater(control(path,[(0,0),(1,0),(0,1)],(-1,0,0,1))['wrong_t_direction'],0)
            self.assertGreater(control(path,[(0,0),(0,0),(0,0)],(1,0,0,1))['degenerate_uv_triangles'],0)
            skew=control(path,[(0,0),(1,0),(.3,1)],(1,0,0,1))
            self.assertEqual((skew['wrong_t_direction'],skew['wrong_w_sign']),(0,0))

    def test_column_footplates_and_stair_support(self):
        _,bounds=geometry()
        platform=bounds['Plataforma concreto']
        self.assertAlmostEqual(platform[0][2],0,places=5)
        self.assertAlmostEqual(platform[1][2],1,places=5)
        columns=[b for n,b in bounds.items() if n.startswith('Coluna estrutural')]
        plates=[b for n,b in bounds.items() if n.startswith('Chapa base coluna')]
        self.assertEqual(len(columns),4)
        self.assertEqual(len(plates),4)
        for lo,hi in columns:
            self.assertAlmostEqual(lo[2],1,places=4)
            self.assertGreaterEqual(lo[0],platform[0][0])
            self.assertLessEqual(hi[0],platform[1][0])
            self.assertGreaterEqual(lo[1],platform[0][1])
            self.assertLessEqual(hi[1],platform[1][1])
        for lo,hi in plates:
            self.assertAlmostEqual(lo[2],1,places=4)
        stairs=sorted([b for n,b in bounds.items() if n.startswith('Degrau maciço')],key=lambda b:b[0][0])
        self.assertEqual(len(stairs),6)
        for i,(lo,hi) in enumerate(stairs):
            self.assertAlmostEqual(lo[2],0,places=5)
            self.assertAlmostEqual(hi[2],(6-i)/6,places=5)
            if i:
                self.assertAlmostEqual(lo[0],stairs[i-1][1][0],places=5)
        supports=[b for n,b in bounds.items() if n.startswith('Poste corrimão escada')]
        self.assertEqual(len(supports),6)
        for lo,hi in supports:
            midpoint=(lo[0]+hi[0])/2
            tread=next(b for b in stairs if b[0][0]<=midpoint<=b[1][0])
            self.assertAlmostEqual(lo[2],tread[1][2],places=4)

    def test_distinct_parts_and_roof(self):
        reader,bounds=geometry()
        for prefix,count in [('Defensa carga',3),('Diagonal treliça',8),('Cobertura ondulada',1),('Tubo pluvial',1)]:
            self.assertEqual(len([n for n in bounds if n.startswith(prefix)]),count)
        roofnode=next(n for n in reader.doc['nodes'] if n.get('name')=='Cobertura ondulada')
        for primitive in reader.doc['meshes'][roofnode['mesh']]['primitives']:
            positions=reader.accessor(primitive['attributes']['POSITION'])
            self.assertGreater(len(positions),900)
        self.assertFalse(any(n.startswith('Parede galpão') for n in bounds))

    def test_render_records(self):
        from PIL import Image
        data=json.loads((OUT/'render-manifest.json').read_text())
        self.assertEqual(data['model_sha256'],hashlib.sha256(MODEL.read_bytes()).hexdigest())
        self.assertEqual(len(data['images']),4)
        for entry in data['images']:
            p=ROOT/entry['file']
            self.assertEqual(entry['sha256'],hashlib.sha256(p.read_bytes()).hexdigest())
            with Image.open(p) as image:
                image.load()
                self.assertEqual(image.size,(1200,820))


if __name__=='__main__':
    unittest.main(verbosity=2)
