"""Visible lateral fold correction; preserves centre65 and existing footprint.
Outward drop .24 over .69 is a revisable visual trial, not a measured angle.
"""
from canopy65 import attach as original_attach

DROP = .24
SPAN = .69


def attach(model, box, components, concrete, metal):
    original_mesh = model.mesh
    first = len(components)

    def displacement(name, point):
        x,y,z = point
        if name in ('primary_canopy_left_triangle65','primary_canopy_left_diagonal65','primary_canopy_left_back65'):
            y -= DROP * max(0,5.89-x) / SPAN
        elif name in ('primary_canopy_right_triangle65','primary_canopy_right_diagonal65','primary_canopy_right_back65'):
            y -= DROP * max(0,x-9.11) / SPAN
        return (x,y,z)

    def bent_mesh(name, faces, material, parent=0):
        mapped = [[displacement(name,p) for p in face] for face in faces]
        return original_mesh(name,mapped,material,parent)

    model.mesh = bent_mesh
    try:
        original_attach(model,box,components,concrete,metal)
    finally:
        model.mesh = original_mesh
    for part in components[first:]:
        if 'vertices' in part:
            changed=[list(displacement(part['name'],p)) for p in part['vertices']]
            if changed != part['vertices']:
                part['vertices']=changed
                part['scope']='User crop correction66: wing folds downward outward, seam/footprint/thickness fixed65. Drop .24 over .69 is visual trial, not measurement. No hidden drainage/construction inferred.'
