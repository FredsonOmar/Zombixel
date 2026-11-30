"""Exported convex pieces, contacts, and finite ground checks; not engineering QA."""
import collections
import sys
import types
import numpy as np
import geometry_common as c

COUNTS={'quadro0_pe':2,'quadro1_pe':2,'quadro0_travessa':1,'quadro1_travessa':1,'tabua_inferior':1,'ripa_':24,'trilho_superior_':2,'longarina_base_':2}

def helper():
    old=sys.modules.get('test_geometry');sys.modules['test_geometry']=types.ModuleType('test_geometry')
    try:return c.load('feeder_convex_observer',c.BAYS/'test_joints.py')
    finally:
        if old is None:del sys.modules['test_geometry']
        else:sys.modules['test_geometry']=old

def shell(faces):
    edges=collections.Counter()
    for face in faces:
        pts=[tuple(p) for p in np.round(face,5)]
        for a,b in zip(pts,pts[1:]+pts[:1]):edges[(a,b)]+=1
    bad=sum(n!=1 or edges[(b,a)]!=1 for (a,b),n in edges.items())
    volume=float(np.einsum('ij,ij->i',faces[:,0],np.cross(faces[:,1],faces[:,2])).sum()/6)
    return bad,volume

def contact(a,b,sat):
    _,na,_=sat.data(a);_,nb,_=sat.data(b)
    for i,ta in enumerate(a):
        for k,tb in enumerate(b):
            if float(na[i]@nb[k])>-1+1e-6 or np.max(np.abs((tb-ta[0])@na[i]))>sat.EPS:continue
            drop=int(np.argmax(np.abs(na[i])));axes=[v for v in range(3) if v!=drop]
            if sat.intersection_area(ta[:,axes],tb[:,axes])/abs(na[i,drop])>sat.AREA_EPS:return True
    return False

