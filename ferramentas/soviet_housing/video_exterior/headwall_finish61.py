"""Analytical paint finish on existing front headwall, geometry unchanged60."""
NAME='primary_headwall_bluegreen61'
def selected(face):
    return all(6.72499<=p[0]<=8.27501 and 2.78999<=p[1]<=3.25001 and abs(p[2]-4.5)<1e-7 for p in face)
def attach(model,groups,plaster,aged,rgb):
    faces=[f for f in groups[plaster] if selected(f)]
    if len(faces)!=2 or any(len(f)!=3 for f in faces):raise RuntimeError('Expected2 existing headwall front triangles61')
    index=model.material(NAME,rgb('3b6767' if aged else '3f7373'),0,.90)
    model.doc['materials'][index]['extras']={'scope':'Onlyexistingflatfrontofprimarylintelwall abovehead60. Analyticalbluegreenfinish, nophoto texture/materialidentityclaim, notphysicalbrightbandrecovery. Geometryandallcornerattributes retained60includingUV0tile2andUV1wall; oldmapsnotconsumedbythisanalyticalfinish.'}
    groups[plaster]=[f for f in groups[plaster] if not selected(f)];groups[index]=faces
    return index
