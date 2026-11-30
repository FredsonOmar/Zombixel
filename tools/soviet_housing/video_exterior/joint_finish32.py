"""Bounded irregular primary joint silhouettes, informed by frame03; not surveyed.

Only existing seams in the primary front region are replaced. No window rings,
wall atlas, rear finish, source-photo pixels or structural damage are introduced.
"""
import math
import random


def selected(name, x, y, z):
    return z > 4.50 and (
        name == 'front_floor_joint' and 3.0 <= x <= 12.0
        or name == 'front_vertical_joint' and 2.98 <= x <= 12.02
    )


def band_faces(name, center, size, aged):
    x, y, z = center
    horizontal = name == 'front_floor_joint'
    length = size[0] if horizontal else size[1]
    thickness = .098 if horizontal else .080
    if not aged:
        thickness *= .79
    # Stable per-strip identity; never use process-randomized Python hash().
    rng = random.Random(110921 + round(x * 100) * 17 + round(y * 100) * 31 + int(horizontal))
    phase = rng.uniform(0, math.tau)
    count = 48 if horizontal else 44
    lower, upper = [], []
    for i in range(count + 1):
        t = i / count
        along = (t - .5) * length
        drift = thickness * (.025 * math.sin(t * 11 + phase) + rng.uniform(-.035, .035))
        half = thickness * (.5 + .08 * math.sin(t * 17 + phase) + rng.uniform(-.12, .12))
        a, b = drift - half, drift + half
        if horizontal:
            lower.append((x + along, y + a))
            upper.append((x + along, y + b))
        else:
            # Swapping the cross-axis ordering keeps the XY front winding CCW.
            lower.append((x + b, y + along))
            upper.append((x + a, y + along))
    front, back = z + size[2] / 2, z - size[2] / 2
    faces = []
    point = lambda xy, depth: (xy[0], xy[1], depth)
    for i in range(count):
        a, b, c, d = lower[i], lower[i+1], upper[i+1], upper[i]
        faces.append([point(p, front) for p in (a, b, c, d)])
        faces.append([point(p, back) for p in (d, c, b, a)])
        faces.append([point(a, back), point(b, back), point(b, front), point(a, front)])
        faces.append([point(c, back), point(d, back), point(d, front), point(c, front)])
    for a, b in ((upper[0], lower[0]), (lower[-1], upper[-1])):
        faces.append([point(a, back), point(b, back), point(b, front), point(a, front)])
    return faces
