"""Local wing span trial .69 -> .55; no change to central roof or seam69.
Compensate Y with the same transverse slope, not a steeper reused drop.
"""
from canopy_step69 import attach as previous_attach

WINGS=frozenset(('primary_canopy_left_triangle65','primary_canopy_right_triangle65',
                 'primary_canopy_left_diagonal65','primary_canopy_right_diagonal65',
                 'primary_canopy_left_back65','primary_canopy_right_back65'))


def mapped(name,point):
    x,y,z=point
    if name in WINGS:
        seam=5.89 if 'left' in name else 9.11
        nx=seam+(x-seam)*.55/.69
        y+=.12/.69*(abs(x-seam)-abs(nx-seam))
        x=nx
    return x,y,z


def attach(model,box,components,concrete,metal):
    original=model.mesh
    first=len(components)
    def narrowed(name,faces,material,parent=0):
        return original(name,[[mapped(name,p) for p in face] for face in faces],material,parent)
    model.mesh=narrowed
    try:previous_attach(model,box,components,concrete,metal)
    finally:model.mesh=original
    for part in components[first:]:
        if part['name'] in WINGS:
            part['vertices']=[list(mapped(part['name'],p)) for p in part['vertices']]
            part['scope']='Wing71 lateral span.55instead.69; seam/length/thickness and crossfall slope fixed69; Y compensates smaller distance. Approximate appearance trial, not surveyed geometry. Centre and separate profile step69 unchanged.'
