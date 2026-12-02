"""Measure actual static GLB scene transforms and laboratory supports."""
from pathlib import Path
import importlib.util
import hashlib
import json
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from audit import Audit, DEFAULT_GLB
spec = importlib.util.spec_from_file_location('gateway_geometry_helpers', ROOT/'ferramentas/walled_gateway/test_assets.py')
helpers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helpers)


def geometry(path):
    audit = Audit(path)
    result = audit.run()
    if result['status'] != 'PASS':
        raise ValueError(result['errors'] + result['warnings'])
    nodes = audit.doc['nodes']
    objects = []
    seen = set()
    identity = [[float(i == j) for j in range(4)] for i in range(4)]
    def visit(index, parent):
        if index in seen:
            raise ValueError('Repeated/cyclic scene node')
        seen.add(index)
        node = nodes[index]
        matrix = helpers.matmul(parent, helpers.node_matrix(node))
        if 'mesh' in node:
            vertices = []
            for primitive in audit.doc['meshes'][node['mesh']]['primitives']:
                positions = audit.accessor(primitive['attributes']['POSITION'])[1]
                vertices.extend(tuple(sum(matrix[i][j]*(*point,1)[j] for j in range(4)) for i in range(3)) for point in positions)
                attrs = primitive['attributes']
                assert 'TANGENT' in attrs and 'NORMAL' in attrs
                normals = audit.accessor(attrs['NORMAL'])[1]
                tangents = audit.accessor(attrs['TANGENT'])[1]
                assert all(abs(sum(n[i]*t[i] for i in range(3))) < .01 for n,t in zip(normals,tangents)), node['name']
            objects.append({'name':node.get('name',''), 'min':[min(v[i] for v in vertices) for i in range(3)], 'max':[max(v[i] for v in vertices) for i in range(3)]})
        for child in node.get('children',[]):
            visit(child,matrix)
    for index in audit.doc['scenes'][audit.doc.get('scene',0)]['nodes']:
        visit(index,identity)
    return objects


def overlap(a, lo, hi):
    return all(a['max'][i] > lo[i]+1e-6 and a['min'][i] < hi[i]-1e-6 for i in range(3))


def run(path):
    objects = geometry(path)
    checks=[]
    def check(label, condition, detail=None):
        checks.append({'check':label,'passed':bool(condition),'detail':detail})
        print(('PASS ' if condition else 'FAIL ')+label)
    def exact(name):
        found=[o for o in objects if o['name']==name]
        assert len(found)==1,(name,len(found))
        return found[0]
    # GLB is Y-up. These are design-space volumes, not inferred empty spots.
    cavity=([ -1.79,.69,-1.74 ],[ -1.17,.875,-1.30 ])
    # A ring counter's object bounds enclose its empty hole. Test actual
    # triangle bounds there rather than the whole mesh bounds.
    blocked=[]
    audit=Audit(path); audit.run()
    def cavity_triangles(index,parent):
        node=audit.doc['nodes'][index]
        matrix=helpers.matmul(parent,helpers.node_matrix(node))
        if 'mesh' in node:
            for p in audit.doc['meshes'][node['mesh']]['primitives']:
                points=audit.accessor(p['attributes']['POSITION'])[1]
                verts=[tuple(sum(matrix[i][j]*(*v,1)[j] for j in range(4)) for i in range(3)) for v in points]
                indices=[v[0] for v in audit.accessor(p['indices'])[1]]
                for start in range(0,len(indices),3):
                    tri=[verts[i] for i in indices[start:start+3]]
                    bounds={'min':[min(v[i] for v in tri) for i in range(3)],'max':[max(v[i] for v in tri) for i in range(3)]}
                    if overlap(bounds,*cavity):
                        blocked.append(node.get('name',''))
        for child in node.get('children',[]):cavity_triangles(child,matrix)
    ident=[[float(i==j) for j in range(4)] for i in range(4)]
    for index in audit.doc['scenes'][audit.doc.get('scene',0)]['nodes']:cavity_triangles(index,ident)
    check('Sink has a real recessed cavity through counter and cabinet',not blocked,blocked)
    check('Sink has a modeled bottom below counter',[o for o in objects if o['name']=='Sink bowl floor' and o['max'][1]<.70])
    aisle=([-2.45,.025,-.75],[2.50,1.85,1.75])
    obstructions=[o['name'] for o in objects if overlap(o,*aisle)]
    check('Design inspection aisle has no mesh bounding-box intrusion',not obstructions,obstructions)
    top=.89
    for name in ['Microscope base','Centrifuge base']:
        o=exact(name)
        check(name+' rests on countertop',abs(o['min'][1]-top)<1e-5 and o['min'][0]>-1.10 and o['max'][0]<1.575 and o['min'][2]>-1.88 and o['max'][2]<-1.10,o)
    floor=exact('Floor')
    for name in ['Bench plinth','Refrigerator body','Refrigerator plinth']:
        o=exact(name)
        check(name+' meets floor',abs(o['min'][1]-floor['max'][1])<1e-5,o)
    shelves=[o for o in objects if o['name'].startswith('Sample cupboard shelf')]
    sides=[o for o in objects if o['name'].startswith('Sample cupboard side')]
    joints=[]
    for a in shelves:
        for b in sides:
            if overlap(a,b['min'],b['max']):
                joints.append([a['name'],b['name']])
    check('Sample shelves butt against sides without overlapping solid bounds',not joints,joints)
    backs=[o for o in objects if o['name'].startswith('Sample cupboard back')]
    wall=exact('Back wall')
    check('Upper cupboards attach to rear wall',len(backs)==3 and all(abs(o['min'][2]-wall['max'][2])<1e-5 for o in backs),backs)
    bottles=[o for o in objects if o['name'].startswith('Unlabelled sample vial')]
    contact=[]
    for bottle in bottles:
        contact.append(any(abs(bottle['min'][1]-s['max'][1])<1e-5 and bottle['min'][0]>s['min'][0] and bottle['max'][0]<s['max'][0] and bottle['min'][2]>s['min'][2] and bottle['max'][2]<s['max'][2] for s in shelves))
    check('All sample vials rest on a shelf',len(bottles)==18 and all(contact),{'vials':len(bottles),'supported':sum(contact)})
    return {'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'checks':checks,'status':'PASS' if all(c['passed'] for c in checks) else 'FAIL','scene_meshes':len(objects),'world_bounds_gltf_y_up':{'min':[min(o['min'][i] for o in objects) for i in range(3)],'max':[max(o['max'][i] for o in objects) for i in range(3)]},'limitations':['AABB assertions are conservative, not collision/navmesh or engineering tests.','Only declared supports and the defined cavity/aisle are measured.']}

if __name__=='__main__':
    path=Path(sys.argv[1]) if len(sys.argv)>1 else DEFAULT_GLB
    target=Path(sys.argv[2]) if len(sys.argv)>2 else ROOT/'output/hospital-laboratory/geometry-validation.json'
    report=run(path)
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(report['status'],sum(c['passed'] for c in report['checks']),'/',len(report['checks']))
    sys.exit(0 if report['status']=='PASS' else 1)
