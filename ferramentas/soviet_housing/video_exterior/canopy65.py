"""User-front/top-led canopy: broad centre and two recessed triangular wings.
Only observed exterior surfaces; proportions are artistic, not surveyed.
No photographed pixels used as textures, no drains or hidden construction.
"""
import math


def bottom(z):
    return 3.02 + .27 * (z - 4.05) / 2.01


def top(z):
    return 3.13 + .25 * (z - 4.05) / 2.01


def shell(outline, low, high):
    lower = [(x, low(z), z) for x, z in outline]
    upper = [(x, high(z), z) for x, z in outline]
    faces = [lower, upper]
    for i in range(len(outline)):
        j = (i + 1) % len(outline)
        faces.append([lower[i], lower[j], upper[j], upper[i]])
    points = lower + upper
    center = [sum(p[k] for p in points) / len(points) for k in range(3)]
    result = []
    for face in faces:
        a = [face[1][k] - face[0][k] for k in range(3)]
        b = [face[2][k] - face[0][k] for k in range(3)]
        n = (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
        if sum(n[k] * (face[0][k] - center[k]) for k in range(3)) < 0:
            face = face[::-1]
        result.append(face)
    return result


def attach(model, box, components, concrete, metal):
    def part(name, outline, low, high, material):
        faces = shell(outline, low, high)
        model.mesh(name, faces, material)
        components.append({'name': name, 'material': model.doc['materials'][material]['name'],
                           'vertices': [list(p) for face in faces for p in face],
                           'scope': 'User-front/top correction65 staging. Visible exterior geometry only, artistic scale and retained slope64; not measured or structural.'})

    def trim(name, start, end, width=.035):
        dx, dz = end[0]-start[0], end[1]-start[1]
        length = math.hypot(dx, dz)
        ox, oz = -dz/length*width/2, dx/length*width/2
        outline = [(start[0]+ox,start[1]+oz),(end[0]+ox,end[1]+oz),
                   (end[0]-ox,end[1]-oz),(start[0]-ox,start[1]-oz)]
        part(name, outline, lambda z:top(z)-.010, lambda z:top(z)+.030, metal)

    part('primary_canopy_centre65', [(5.89,4.05),(9.11,4.05),(9.11,6.06),(5.89,6.06)], bottom, top, concrete)
    # Both wings stop behind the centre front; neither has a horizontal
    # transverse fascia hanging below the main roof.
    part('primary_canopy_left_triangle65', [(5.20,4.50),(5.89,4.50),(5.89,5.70)], bottom, top, concrete)
    part('primary_canopy_right_triangle65', [(9.11,4.50),(9.80,4.50),(9.11,5.70)], bottom, top, concrete)
    box('primary_canopy_centre_fascia65',7.50,3.34,6.075,3.26,.09,.03,metal)
    trim('primary_canopy_left_seam65',(5.89,4.50),(5.89,6.06))
    trim('primary_canopy_right_seam65',(9.11,4.50),(9.11,6.06))
    trim('primary_canopy_left_diagonal65',(5.20,4.50),(5.89,5.70))
    trim('primary_canopy_right_diagonal65',(9.80,4.50),(9.11,5.70))
    trim('primary_canopy_left_back65',(5.20,4.515),(5.89,4.515))
    trim('primary_canopy_right_back65',(9.11,4.515),(9.80,4.515))
    trim('primary_canopy_centre_back65',(5.89,4.515),(9.11,4.515),.025)
