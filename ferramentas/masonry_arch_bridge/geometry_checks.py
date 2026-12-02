"""Bridge-specific finite support, curved opening and solid controls."""
import hashlib,json,math,sys
from pathlib import Path
import numpy as np
import geometry_common as common


def inspect(nodes):
    errors=[];checks={}
    def check(ok,message):
        if not ok:errors.append(message)
    allfaces=np.concatenate([f for _,f in nodes]);lo=allfaces.min((0,1));hi=allfaces.max((0,1))
    check(np.max(np.abs(lo-[-4.7,-2.46,0]))<.01,'Minimum design bounds mismatch')
    check(np.max(np.abs(hi-[4.7,2.46,4.92]))<.01,'Maximum design bounds mismatch')
    checks['bounds_author_xyz']={'min':lo.tolist(),'max':hi.tolist()}
    def group(prefix,count):
        values=[(n,f) for n,f in nodes if n.startswith(prefix)]
        check(len(values)==count,'Required component count: '+prefix)
        return values
    feet=group('Abutment foot',2);uppers=group('Abutment upper',2);ends=group('End transition support',2)
    deck=group('Deck',1);parapets=group('Parapet',4)
    rings=group('Arch barrel wedge',32);group('Arch face voussoir',64)
    ground=[]
    for name,faces in feet+ends:
        a=faces.min((0,1));b=faces.max((0,1))
        for x in np.linspace(a[0]+.05,b[0]-.05,3):
            for y in (-1.8,0,1.8):
                hits=common.heights(faces,x,y);gap=float(hits.min()) if len(hits) else None
                ground.append({'node':name,'x':float(x),'y':y,'gap_m':gap})
                check(gap is not None and abs(gap)<1e-5,'Ground contact: '+name)
    checks['ground_support_samples']=ground
    contacts=[]
    for name,faces in uppers+parapets:
        a=faces.min((0,1));b=faces.max((0,1));others=np.concatenate([f for n,f in nodes if n!=name])
        for x in np.linspace(a[0]+.08,b[0]-.08,3):
            y=float((a[1]+b[1])/2);bottom=common.heights(faces,x,y)
            support=common.heights(others,x,y)
            if len(bottom):support=support[support<=bottom.min()+1e-5]
            gap=float(bottom.min()-support.max()) if len(bottom) and len(support) else None
            contacts.append({'node':name,'x':float(x),'y':y,'gap_m':gap})
            check(gap is not None and abs(gap)<1e-5,'Upper component contact: '+name)
    checks['upper_contact_samples']=contacts
    aperture=[];curvature=[]
    through=allfaces[:,:,[0,2,1]]
    for x in np.linspace(-2.25,2.25,9):
        inner=1.1+math.sqrt(2.5**2-x*x)
        for fraction in (.15,.5,.85):
            z=inner*fraction;hits=common.heights(through,x,z)
            aperture.append({'x':float(x),'z':z,'blocked':bool(len(hits))})
            check(not len(hits),'Underpass obstructed')
        for y in (-1.8,0,1.8):
            hits=common.heights(allfaces,x,y);hits=hits[hits>.05]
            first=float(hits.min()) if len(hits) else None
            curvature.append({'x':float(x),'y':y,'intrados_z':first,'analytic_circle_z':inner})
            check(first is not None and abs(first-inner)<.015,'Missing curved intrados')
    checks['aperture_samples']=aperture;checks['intrados_samples']=curvature
    solids=[]
    for x in (-3.3,3.3):
        for z in (.3,1.5,3.5):
            hits=common.heights(through,x,z);solids.append(bool(len(hits)))
            check(bool(len(hits)),'Missing abutment positive solid control')
    checks['abutment_solid_hits']=sum(solids)
    # The same through-assembly observer must detect a synthetic curtain.
    cap=np.array([[[-2.5,0,0],[2.5,0,0],[2.5,0,3.8]],[[-2.5,0,0],[2.5,0,3.8],[-2.5,0,3.8]]])
    capped=np.concatenate((allfaces,cap))[:,:,[0,2,1]]
    negatives=[bool(len(common.heights(capped,row['x'],row['z']))) for row in aperture]
    check(all(negatives),'Synthetic aperture cap not detected')
    checks['synthetic_curtain_hits']=sum(negatives)
    if len(deck)==1:
        deck_faces=deck[0][1];supports=np.concatenate([f for n,f in nodes if n!=deck[0][0] and not n.startswith('Parapet')])
        samples=[]
        for x in (-4.4,-3.3,-2,-1,0,1,2,3.3,4.4):
            for y in (-1.8,0,1.8):
                h=common.heights(deck_faces,x,y);s=common.heights(supports,x,y)
                s=s[s<=h.min()+1e-5] if len(h) else s
                gap=float(h.min()-s.max()) if len(h) and len(s) else None
                samples.append({'x':x,'y':y,'gap_m':gap})
                check(gap is not None and abs(gap)<1e-5,'Deck lacks sampled support')
        checks['deck_support_samples']=samples
    return {'passed':not errors,'errors':errors,'checks':checks,'limitations':'Finite support/opening samples and design-specific geometry, not physics, engineering or navigation certification.'}


def main():
    path=Path(sys.argv[1]) if len(sys.argv)>1 else common.DEFAULT
    nodes=common.collect(path);report=inspect(nodes)
    controls={}
    for prefix,key in (('Abutment foot','missing_foot'),('Parapet','raised_parapets')):
        if key=='missing_foot':changed=[(n,f) for n,f in nodes if not n.startswith(prefix)]
        else:changed=[(n,f+np.array([0,0,.1]) if n.startswith(prefix) else f) for n,f in nodes]
        controls[key]=not inspect(changed)['passed']
    assert all(controls.values()),controls
    report.update(model=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),negative_controls=controls)
    print(json.dumps(report,indent=2));return 0 if report['passed'] else 1
