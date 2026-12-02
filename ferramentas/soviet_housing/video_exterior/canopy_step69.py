"""Separate centre rear profile from lower wing profiles via visible height step.
Retain68 footprints and lower faces. Central top +.10 is a visual trial, not
measurement. No guessed gap, hidden attachment or drainage construction.
"""
from canopy_back68 import attach as previous_attach


def mapped(name, point):
    x,y,z = point
    if name == 'primary_canopy_centre_back65':
        old_top = 3.13 + .25*(z-4.05)/2.01 + .15
        if abs(y-old_top)<1e-8:
            y += .10
    return (x,y,z)


def attach(model, box, components, concrete, metal):
    original = model.mesh
    first = len(components)

    def stepped(name, faces, material, parent=0):
        return original(name, [[mapped(name,p) for p in face] for face in faces], material, parent)

    model.mesh = stepped
    try:
        previous_attach(model,box,components,concrete,metal)
    finally:
        model.mesh = original
    for component in components[first:]:
        if component['name'] == 'primary_canopy_centre_back65':
            component['vertices'] = [list(mapped(component['name'],p)) for p in component['vertices']]
            component['scope'] = 'Correction69: centre rear profile has its own taller end face, above separately terminated wing profiles. Lower face and footprint exact68; top +.10 visual trial, no invented physical gap or hidden construction.'
