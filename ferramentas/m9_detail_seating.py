"""Seat cosmetic surface details on source triangles, without altering pivots."""
import math
import struct
from build_ak47_classic import tube, unit, cross


def rows(model, index, width=3):
    accessor = model.doc['accessors'][index]
    view = model.doc['bufferViews'][accessor['bufferView']]
    offset = view.get('byteOffset', 0)+accessor.get('byteOffset', 0)
    kind = 'I' if accessor['componentType'] == 5125 else 'f'
    return list(struct.iter_unpack('<'+kind*width, model.data[offset:offset+accessor['count']*width*4]))


def support_triangles(model, names):
    nodes = {n['name']: n for n in model.doc['nodes']}
    triangles = []
    for name in names:
        for primitive in model.doc['meshes'][nodes[name]['mesh']]['primitives']:
            points = rows(model, primitive['attributes']['POSITION'])
            indices = [v[0] for v in rows(model, primitive['indices'], 1)]
            triangles.extend(tuple(points[i] for i in indices[j:j+3]) for j in range(0, len(indices), 3))
    return triangles


def surface_at(triangles, x, y, sign):
    candidates = []
    for a, b, c in triangles:
        det = (b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(det) < 1e-10:
            continue
        u = ((b[1]-c[1])*(x-c[0])+(c[0]-b[0])*(y-c[1]))/det
        v = ((c[1]-a[1])*(x-c[0])+(a[0]-c[0])*(y-c[1]))/det
        if min(u, v) >= -1e-5 and u+v <= 1+1e-5:
            height = sign*(u*a[2]+v*b[2]+(1-u-v)*c[2])
            dx = sign*((b[1]-c[1])*(a[2]-c[2])+(c[1]-a[1])*(b[2]-c[2]))/det
            dy = sign*((c[0]-b[0])*(a[2]-c[2])+(a[0]-c[0])*(b[2]-c[2]))/det
            candidates.append((height, dx, dy))
    if not candidates:
        raise ValueError(f'Detail has no supporting surface at {(x, y)}')
    return max(candidates, key=lambda row: row[0])


def subdivide_slot(model, node, levels=2):
    """Let the thin stripe follow interior facets, not only its end corners."""
    for primitive in model.doc['meshes'][node['mesh']]['primitives']:
        attrs = {key: rows(model, index, 2 if key == 'TEXCOORD_0' else 3) for key, index in primitive['attributes'].items()}
        indices = [v[0] for v in rows(model, primitive['indices'], 1)]
        faces = [[{key: data[i] for key, data in attrs.items()} for i in indices[j:j+3]] for j in range(0, len(indices), 3)]
        def midpoint(a, b):
            return {key: tuple((x+y)/2 for x, y in zip(a[key], b[key])) for key in a}
        for _ in range(levels):
            split = []
            for a, b, c in faces:
                ab, bc, ca = midpoint(a, b), midpoint(b, c), midpoint(c, a)
                split.extend(([a, ab, ca], [ab, b, bc], [ca, bc, c], [ab, bc, ca]))
            faces = split
        flat = [v for face in faces for v in face]
        for key in attrs:
            primitive['attributes'][key] = model.accessor([v[key] for v in flat], 'VEC2' if key == 'TEXCOORD_0' else 'VEC3', 2 if key == 'TEXCOORD_0' else 3, bounds=key == 'POSITION')
        primitive['indices'] = model.accessor(list(range(len(flat))), 'SCALAR', 1, 5125, 34963)


def seat(model, name, supports, sign, shift_y=0, depth_scale=1):
    node = next(n for n in model.doc['nodes'] if n['name'] == name)
    is_slot = name.startswith('Screw_slot_')
    if is_slot:
        subdivide_slot(model, node)
    elif name.startswith(('Grip_screw_', 'Grip_screw_recess_')) and name.endswith('_272'):
        subdivide_slot(model, node, levels=1)
    triangles = support_triangles(model, supports)
    for primitive in model.doc['meshes'][node['mesh']]['primitives']:
        points = rows(model, primitive['attributes']['POSITION'])
        normals = rows(model, primitive['attributes']['NORMAL'])
        inner = min(sign*p[2] for p in points)
        fitted, adjusted = [], []
        for (x, y, z), (nx, ny, nz) in zip(points, normals):
            y += shift_y
            height, dx, dy = surface_at(triangles, x, y, sign)
            contact_offset = .00015 if is_slot else -.0001
            fitted.append((x, y, sign*(height+contact_offset+depth_scale*(sign*z-inner))))
            # Inverse-transpose of z'=z+sign*height(x,y). Retain the
            # original cap/chamfer normal groups instead of global smoothing.
            normal = (nx-sign*dx*nz/depth_scale, ny-sign*dy*nz/depth_scale, nz/depth_scale)
            length = math.sqrt(sum(v*v for v in normal))
            adjusted.append(tuple(v/length for v in normal))
        primitive['attributes']['POSITION'] = model.accessor(fitted, 'VEC3', 3, bounds=True)
        primitive['attributes']['NORMAL'] = model.accessor(adjusted, 'VEC3', 3)


def rigid_grip_screw(model, sign, suffix, cx, cy):
    """Round rigid exterior cap; only the bedding underside follows the grip."""
    nodes = {n['name']: n for n in model.doc['nodes']}
    support = support_triangles(model, [f'Domed_checkered_grip_{sign}'])
    height, dx, dy = surface_at(support, cx, cy, sign)
    normal = unit((-dx, -dy, sign))
    u = unit((1, 0, sign*dx))
    v = cross(normal, u)
    def point(x, y, depth):
        return (cx+u[0]*x+v[0]*y+normal[0]*depth,
                cy+u[1]*x+v[1]*y+normal[1]*depth,
                sign*height+u[2]*x+v[2]*y+normal[2]*depth)
    def circle(radius):
        return [(radius*math.cos(i*math.tau/48), radius*math.sin(i*math.tau/48)) for i in range(48)]
    def clip(poly, bound, above):
        result = []
        for a, b in zip(poly, poly[1:]+poly[:1]):
            inside_a = a[1] >= bound if above else a[1] <= bound
            inside_b = b[1] >= bound if above else b[1] <= bound
            if inside_a:
                result.append(a)
            if inside_a != inside_b:
                t = (bound-a[1])/(b[1]-a[1])
                result.append((a[0]+t*(b[0]-a[0]), bound))
        return result
    def replace(name, faces):
        target = nodes[name]
        material = model.doc['meshes'][target['mesh']]['primitives'][0]['material']
        temporary = model.mesh(name, faces, material)
        target['mesh'] = model.doc['nodes'].pop()['mesh']
        model.doc['nodes'][0]['children'].remove(temporary)

    rim = circle(.023)
    # The original upper footprint straddled the steep perimeter bevel. Its
    # centre is now just inside the broad panel so a rigid low cap fits there.
    residuals = []
    for scale in (0, .25, .5, .75, 1):
        for x, y in rim:
            p = point(x*scale, y*scale, 0)
            residuals.append((surface_at(support, p[0], p[1], sign)[0]-sign*p[2])/abs(normal[2]))
    base_top = max(0, max(residuals))+.00045
    def bed(x, y):
        p = point(x, y, 0)
        return (p[0], p[1], sign*(surface_at(support, p[0], p[1], sign)[0]-.0001))
    faces = [[point(x, y, base_top) for x, y in rim]]
    inner = [bed(0, 0)]*len(rim)
    for scale in (.25, .5, .75, 1):
        outer = [bed(x*scale, y*scale) for x, y in rim]
        for i in range(len(rim)):
            j = (i+1)%len(rim)
            if scale == .25:
                faces.append([inner[i], outer[j], outer[i]])
            else:
                faces.extend(([inner[i], inner[j], outer[j]], [inner[i], outer[j], outer[i]]))
        inner = outer
    for i, (x, y) in enumerate(rim):
        j = (i+1)%len(rim)
        faces.append([inner[i], inner[j], point(*rim[j], base_top), point(x, y, base_top)])
    replace(f'Grip_screw_recess_{sign}_{suffix}', faces)

    outline = circle(.018)
    half_slot = .00125
    upper = clip(outline, half_slot, True)
    lower = clip(outline, -half_slot, False)
    strip = clip(clip(outline, half_slot, False), -half_slot, True)
    bottom, top = base_top-.0001, base_top+.00115
    floor = top-.00065
    faces = [[point(x, y, top) for x, y in cap] for cap in (upper, lower)]
    faces.extend(([point(x, y, bottom) for x, y in outline[::-1]],
                  [point(x, y, floor) for x, y in strip]))
    # Split the outer circle at the groove boundaries. No painted stripe
    # floating over a warped disk: the groove has real shallow side walls.
    for poly, depth in ((upper, top), (lower, top), (strip, floor)):
        for a, b in zip(poly, poly[1:]+poly[:1]):
            boundary = abs(a[1]-b[1]) < 1e-10 and abs(abs(a[1])-half_slot) < 1e-10
            if boundary:
                if depth == top:
                    faces.append([point(*a, floor), point(*b, floor), point(*b, top), point(*a, top)])
            else:
                faces.append([point(*a, bottom), point(*b, bottom), point(*b, depth), point(*a, depth)])
    replace(f'Grip_screw_{sign}_{suffix}', faces)
    slot_bottom, slot_top = floor-.0001, floor+.00015
    # Leave a small clearance from the groove walls, including at the curved
    # ends. The recessed dark floor must not intersect the raised cap edge.
    slot = clip(clip(circle(.0179), half_slot-.00025, False), -half_slot+.00025, True)
    faces = [[point(x, y, slot_top) for x, y in slot],
             [point(x, y, slot_bottom) for x, y in slot[::-1]]]
    for a, b in zip(slot, slot[1:]+slot[:1]):
        faces.append([point(*a, slot_bottom), point(*b, slot_bottom), point(*b, slot_top), point(*a, slot_top)])
    replace(f'Screw_slot_{sign}_{suffix}', faces)


def seat_exterior_details(model):
    for sign in (-1, 1):
        grip = f'Domed_checkered_grip_{sign}'
        for suffix, x, y in ((272, .295, .087), (625, .394, -.245)):
            rigid_grip_screw(model, sign, suffix, x, y)
        seat(model, f'Medallion_border_{sign}', [grip], sign)
        seat(model, f'Medallion_face_{sign}', [f'Medallion_border_{sign}'], sign)
        frame = ['Sculpted_frame_and_backstrap']
        for family in ('Takedown_lever', 'Slide_catch', 'Frame_pin'):
            seat(model, f'{family}_{sign}', frame, sign)
        seat(model, f'Takedown_pivot_{sign}', [f'Takedown_lever_{sign}', *frame], sign)
        # Do not drape a single button over frame AND raised grip edge: that
        # shears the cylinder into a projecting stalk. Replace only this
        # exterior detail with a compact low cap wholly on the flat frame.
        for family, radius, low, high in [('Magazine_release', .011, .0519, .0534),
                                          ('Magazine_release_inner', .008, .0533, .0550)]:
            name = f'{family}_{sign}'
            node = next(n for n in model.doc['nodes'] if n['name'] == name)
            material = model.doc['meshes'][node['mesh']]['primitives'][0]['material']
            parent = next(i for i, n in enumerate(model.doc['nodes']) if n['name'] == 'ControlsModule')
            node.pop('mesh'); node['name'] = 'Superseded_'+name
            tube(model, name, (.217, -.012, sign*low), (.217, -.012, sign*high), radius, material, 28, parent=parent)
        slide = [f'Open_top_slide_side_{sign}']
        seat(model, f'Safety_pivot_{sign}', slide, sign)
        seat(model, f'Safety_paddle_{sign}', [f'Safety_pivot_{sign}', *slide], sign)
        for family in ('Red_safety_dot', 'Rear_slide_pin'):
            seat(model, f'{family}_{sign}', slide, sign)
