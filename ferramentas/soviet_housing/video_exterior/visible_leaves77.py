"""Small original folded leaf surfaces from visible-reference placement leads.
No source pixels, species identification or hidden anatomy. Static render-only
open surfaces; not a claimed collision/physical/botanical simulation.
"""
from pathlib import Path
import json
import math
import random
from materials import rgb

ROOT=Path(__file__).resolve().parents[3]
PICKS=ROOT/'docs/main/references/soviet-buildings/user-canopy-correction65/visible-leaves77/picks.json'


def attach(model,components,aged):
    if not aged:
        return
    tones=('9c703d','b88a50','916139','c2985e','8c663e')
    materials=[]
    for i,tone in enumerate(tones):
        slot=model.material('visible_leaf77_tone_'+str(i),rgb(tone),0,.96)
        model.doc['materials'][slot]['doubleSided']=True
        model.doc['materials'][slot]['extras']={'scope':'Original dry leaf-like surface77; colour approximation from visible references, not species or physical material.'}
        materials.append(slot)
    rng=random.Random(77031)
    # Pointed irregular boundary, not repeated ellipses or spokes.
    template=((-1,0),(-.52,.68),(.12,1),(.67,.50),(1,0),(.55,-.47),(-.10,-.81),(-.62,-.45))
    for i,row in enumerate(json.loads(PICKS.read_text())['items']):
        x,y,z=row['builder_contact_xyz']
        length=rng.uniform(.038,.070)
        width=length*rng.uniform(.48,.76)
        angle=rng.uniform(0,math.tau)
        ca,sa=math.cos(angle),math.sin(angle)
        boundary=[]
        for j,(u,v) in enumerate(template):
            u*=length*.5*rng.uniform(.88,1.10)
            v*=width*.5*rng.uniform(.88,1.10)
            dx,dz=u*ca-v*sa,u*sa+v*ca
            curl=0 if j in (0,4) else rng.uniform(.0005,.0018)
            boundary.append((x+dx,y+.25/2.01*dz+curl,z+dz))
        ridge=(x,y+rng.uniform(.0014,.0025),z)
        faces=[]
        for j in range(len(boundary)):
            face=[ridge,boundary[j],boundary[(j+1)%len(boundary)]]
            a,b=[tuple(face[k][d]-face[0][d] for d in range(3)) for k in (1,2)]
            ny=a[2]*b[0]-a[0]*b[2]
            if ny<0:face=face[::-1]
            faces.append(face)
        material=materials[i%len(materials)]
        model.mesh(row['id'],faces,material)
        components.append({'name':row['id'],'material':model.doc['materials'][material]['name'],
                           'vertices':[list(p) for face in faces for p in face],
                           'reference_pixel':row['reference_pixel'],'contact_xyz':row['builder_contact_xyz'],
                           'scope':'Visible leaf-like prop77, manually picked approximate placement. Two endpoints contact retained75roof; slight authorial fold. Open cosmetic surface, no collision/species/hidden detail claim.'})
