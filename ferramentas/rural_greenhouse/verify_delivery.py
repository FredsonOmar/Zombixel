"""Independent delivery reconciliation; checks the actual exported geometry."""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import sys
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output/rural-greenhouse'
MODEL=ROOT/'assets/environment_3d/rural_greenhouse/estufa_rural.glb'
sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
from validate import Audit

def roof_signature_check(path):
    a=Audit(path);a.container();a.make_views()
    nodes=a.doc['nodes'];parents={child:i for i,n in enumerate(nodes) for child in n.get('children',[])}
    def world(i):
        n=nodes[i]
        if 'matrix' in n:m=np.array(n['matrix']).reshape(4,4).T
        else:
            x,y,z,w=n.get('rotation',[0,0,0,1]);s=n.get('scale',[1,1,1]);m=np.eye(4)
            m[:3,:3]=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])@np.diag(s)
            m[:3,3]=n.get('translation',[0,0,0])
        return world(parents[i])@m if i in parents else m
    signatures=[]
    for i,n in enumerate(nodes):
        if not n.get('name','').startswith('Roof longitudinal glazing bar') or 'mesh' not in n:continue
        points=[]
        for p in a.doc['meshes'][n['mesh']]['primitives']:
            xyz=np.array(a.accessor(p['attributes']['POSITION'])[1]);pts=(np.c_[xyz,np.ones(len(xyz))]@world(i).T)[:,:3]
            points.extend(tuple(np.round(v,6)) for v in pts)
        signatures.append(tuple(sorted(set(points))))
    return {'bar_count':len(signatures),'unique_geometries':len(set(signatures)),'passed':len(signatures)==5 and len(set(signatures))==5}

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--ridge-only',type=Path);args=parser.parse_args()
    if args.ridge_only:
        check=roof_signature_check(args.ridge_only);print(json.dumps(check));return 0 if check['passed'] else 1
    digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    h=digest(MODEL);meta=json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf-8'))
    render=json.loads((OUT/'render-manifest.json').read_text());browser=json.loads((OUT/'browser-validation.json').read_text())
    geom=json.loads((OUT/'geometry-samples.json').read_text());val=json.loads((OUT/'validation.json').read_text())
    assert h==meta['sha256']==render['model_sha256']==browser['unchanged_model']['sha256']==geom['model_sha256']
    assert not val['errors'] and val['tangent_basis']['passed']
    for entry in render['images']:
        path=OUT/entry['path'];assert digest(path)==entry['sha256']
        with Image.open(path) as image:image.load()
    assert geom['passed'] and all(s['passed'] for s in geom['samples'])
    assert browser['orbit'] and browser['zoom'] and not browser['render_errors']
    assert len(browser['results'])==3 and all(x['listener_closed'] and x['supervisor_closed'] and x['browser_closed'] for x in browser['results'])
    ridge=roof_signature_check(MODEL);assert ridge['passed'],ridge
    baseline=json.loads((OUT/'protected-baseline.json').read_text());changed=[p for p,h0 in baseline.items() if not (ROOT/p).is_file() or digest(ROOT/p)!=h0]
    assert not changed,changed
    claim=json.loads((ROOT/'ferramentas/rural_greenhouse/ownership.json').read_text());assert claim['owner']=='urban-street-patient-room-laundry-sequence'
    for source in meta['sources']:assert digest(ROOT/source['path'])==source['sha256']
    report={'passed':True,'sha256':h,'meshes':meta['meshes'],'triangles':meta['triangles'],'ridge':ridge,'geometric_ray_samples':len(geom['samples']),'render_images':len(render['images']),'protected_files':len(baseline),'source_changes':changed,'glb_bytes':MODEL.stat().st_size,'review_html_bytes':(OUT/'review.html').stat().st_size,'reused_renderer_bytes':sum((ROOT/'ferramentas/catalog_ui'/p).stat().st_size for p in ['viewer.js','vendor.js']),'dimensions_source_xyz':[b[1]-b[0] for b in meta['bounds_source_xyz']]}
    (OUT/'parent-verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report,indent=2));return 0
if __name__=='__main__':raise SystemExit(main())
