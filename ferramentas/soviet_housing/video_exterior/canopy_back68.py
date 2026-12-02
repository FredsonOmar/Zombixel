"""Raised rear edges identified by the user's orange marks, staging only.
Retain slope67. Raise existing rear profiles, not the wing surface or outline.
The .12 added height is a visual approximation, not a recovered measurement.
"""
from canopy_slope67 import attach as prior_attach

REAR_NAMES = frozenset(('primary_canopy_left_back65', 'primary_canopy_right_back65', 'primary_canopy_centre_back65'))


def mapped(name, point):
    x,y,z = point
    if name in REAR_NAMES:
        lateral = .12 * (max(0,5.89-x) if name=='primary_canopy_left_back65' else max(0,x-9.11) if name=='primary_canopy_right_back65' else 0) / .69
        old_top = 3.13 + .25*(z-4.05)/2.01 + .030 - lateral
        if abs(y-old_top)<1e-8:
            y += .12
    return (x,y,z)


def attach(model, box, components, concrete, metal):
    original = model.mesh
    first = len(components)

    def raised(name, faces, material, parent=0):
        return original(name,[[mapped(name,p) for p in face] for face in faces],material,parent)

    model.mesh = raised
    try:
        prior_attach(model,box,components,concrete,metal)
    finally:
        model.mesh = original
    for component in components[first:]:
        if component['name'] in REAR_NAMES:
            component['vertices'] = [list(mapped(component['name'],p)) for p in component['vertices']]
            component['scope'] = 'Marked rear upstands68: existing lower face and footprint retained67; top raised.12. User reference informs visible vertical edge, approximate height only. No hidden construction or drainage added.'
