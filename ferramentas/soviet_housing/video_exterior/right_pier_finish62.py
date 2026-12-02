"""Reuse existing headwall paint61 on only right primary pier flat front."""
def selected(face):
    return all(8.27499<=p[0]<=9.00001 and .54999<=p[1]<=3.25001 and abs(p[2]-4.5)<1e-7 for p in face)
def attach(groups,plaster,paint):
    faces=[f for f in groups[plaster] if selected(f)]
    if len(faces)!=2 or any(len(f)!=3 for f in faces):raise RuntimeError('Expected2 existing right pier front triangles62')
    groups[plaster]=[f for f in groups[plaster] if not selected(f)]
    groups[paint].extend(faces)
