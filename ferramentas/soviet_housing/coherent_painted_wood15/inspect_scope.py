"""Read-only wood-scope discovery from the current exact shell and libraries."""
from pathlib import Path
from collections import defaultdict
import importlib.util,json
ROOT=Path(__file__).resolve().parents[3]
s=importlib.util.spec_from_file_location('wood15_reader',ROOT/'ferramentas/soviet_housing/khrushchyovka_section01/validate_section.py')
assert s is not None and s.loader is not None
q=importlib.util.module_from_spec(s);s.loader.exec_module(q)
SOURCE=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-threshold-shadow14/inspecao'
def inspect(path):
    d,b=q.read(path);pending=list(d['scenes'][d.get('scene',0)]['nodes']);seen=set();roles=defaultdict(list)
    while pending:
        i=pending.pop();assert i not in seen;seen.add(i);n=d['nodes'][i];pending.extend(n.get('children',[]))
        if 'mesh' not in n:continue
        for pi,p in enumerate(d['meshes'][n['mesh']]['primitives']):
            role=d['materials'][p['material']]['name'];roles[role].append((n['name'],q.values(d,b,p['indices']).size//3))
    return {'path':str(path),'sha256':q.sha(path),'roles':{role:{'primitives':len(items),'triangles':sum(x[1] for x in items),'example_nodes':[x[0] for x in items[:8]],'material':next(m for m in d['materials'] if m['name']==role)} for role,items in roles.items()}}
def main():
    for name in ['secao_simetrica','open_rail','open_partial','glazed_smooth','glazed_siding','glazed_aged']:
        print(json.dumps(inspect(SOURCE/(name+'.glb')),ensure_ascii=False))
if __name__=='__main__':main()
