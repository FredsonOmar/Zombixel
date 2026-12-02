"""Local bulb-contour82 only; retains all81 materials and accepted roof79.
Refined profile is artistic interpolation, not recovered hidden construction.
"""
from pathlib import Path
import copy,hashlib,json,math,os,runpy,struct

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/soviet-housing-video-exterior/review-65/bulb-contour82'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def profile():
    # Monotone Hermite upper shoulder, unchanged neck and maximum width.
    knots=[(.068,.025),(.100,.028),(.121,.043),(.148,.056)]
    secants=[(b[1]-a[1])/(b[0]-a[0]) for a,b in zip(knots,knots[1:])]
    slopes=[0,2/(1/secants[0]+1/secants[1]),2/(1/secants[1]+1/secants[2]),0]
    result=[(.068,0),knots[0]]
    for i,(a,b) in enumerate(zip(knots,knots[1:])):
        span=b[0]-a[0]
        for j in range(1,5):
            t=j/4
            radius=(2*t**3-3*t*t+1)*a[1]+(t**3-2*t*t+t)*span*slopes[i]+(-2*t**3+3*t*t)*b[1]+(t**3-t*t)*span*slopes[i+1]
            result.append((a[0]+t*span,radius))
    # Lower half ellipse rounds the tip, without changing lowest datum.
    for i in range(1,19):
        angle=math.pi/2*i/18
        result.append((.148+.070*math.sin(angle),0 if i==18 else .056*math.cos(angle)))
    assert len(result)==32
    return result


def main():
    target=Path(os.environ.get('CONTOUR82_OUT',str(OUT/'candidate-refined'))).resolve()
    if not target.is_relative_to(OUT.resolve()) or target==OUT.resolve() or target.exists():raise RuntimeError('Fresh owned82 target required')
    claim=json.loads((OUT/'claim.json').read_text());assert claim['owner']=='soviet-housing-conversation-video-exterior'
    assert sha('C:/Projects/regression-automation/state/STOP')==claim['STOP_sha256']
    assert sha(claim['top_approval'])==claim['top_approval_sha256']
    prior=json.loads(Path(claim['previous_delivery']).read_text())
    for path,digest in prior['sources'].items():assert sha(path)==digest
    helper=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')),run_name='contour82_geometry_helpers')
    triangles=helper['lathe'](profile());assert len(triangles)==1920
    outputs=[]
    for row in claim['before81_models']:
        assert sha(row['path'])==row['sha256'];doc,blob=helper['read'](row['path'])
        matches=[(i,m) for i,m in enumerate(doc['meshes']) if m['name']=='primary_lamp81_bulb'];assert len(matches)==1
        mesh,m=matches[0];assert len(m['primitives'])==1;slot=m['primitives'][0]['material'];assert doc['materials'][slot]['name']=='primary_lamp81_bulb'
        oldnodes=copy.deepcopy(doc['nodes'])
        blob=helper['add_mesh'](doc,blob,'primary_lamp81_bulb',triangles,slot,reuse_mesh=mesh)
        doc['nodes']=oldnodes
        doc['buffers'][0]['byteLength']=len(blob)
        text=json.dumps(doc,separators=(',',':'),allow_nan=False).encode('utf-8');text+=b' '*(-len(text)%4)
        data=struct.pack('<III',0x46546c67,2,28+len(text)+len(blob))+struct.pack('<II',len(text),0x4e4f534a)+text+struct.pack('<II',len(blob),0x004e4942)+blob
        outputs.append((Path(row['path']).name,data))
    target.mkdir()
    for name,data in outputs:
        path=target/name
        with path.open('xb') as handle:handle.write(data)
        print('CONTOUR82_MODEL',path,sha(path),flush=True)
    for row in claim['before81_models']:assert sha(row['path'])==row['sha256']


if __name__=='__main__':main()
