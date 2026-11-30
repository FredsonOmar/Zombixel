from __future__ import annotations

import hashlib
import json
import math
import struct
from pathlib import Path

import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[2]
ASSET_DIR = ROOT / "assets/3d/mapas/environment_3d/commercial_office_tower"
OUTPUT_DIR = ROOT / "output/commercial-office-tower/revision-88-ergonomic-chair"
SOURCE = ASSET_DIR / "edificio_comercial_quinas_arredondadas_R86.glb"
CHAIR = ASSET_DIR / "cadeira_executiva_ergonomica_R88.glb"
TOWER = ASSET_DIR / "edificio_comercial_cadeiras_ergonomicas_R88.glb"


def unit(v):
    v = np.asarray(v, dtype=float)
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else v


def signed_power(value, exponent):
    return math.copysign(abs(value) ** exponent, value)


class Mesh:
    def __init__(self, name: str, material: str):
        self.name = name
        self.material = material
        self.p: list[tuple[float, float, float]] = []
        self.uv: list[tuple[float, float]] = []
        self.f: list[tuple[int, int, int]] = []

    def vertex(self, p, uv=(0.0, 0.0)):
        self.p.append(tuple(float(x) for x in p))
        self.uv.append(tuple(float(x) for x in uv))
        return len(self.p) - 1

    def tri(self, a, b, c):
        self.f.append((int(a), int(b), int(c)))

    def copy_transformed(self, matrix, name=None):
        result = Mesh(name or self.name, self.material)
        mat = np.asarray(matrix, dtype=float)
        rot = mat[:3, :3]
        points = np.asarray(self.p, dtype=float)
        if len(points):
            homogeneous = np.column_stack([points, np.ones(len(points))])
            result.p = [tuple(x[:3]) for x in (mat @ homogeneous.T).T]
            result.uv = list(self.uv)
            result.f = list(self.f)
        return result


class Meshes:
    def __init__(self):
        self.by_name: dict[str, Mesh] = {}

    def add(self, name, material):
        if name in self.by_name:
            raise ValueError(f"Duplicate mesh name: {name}")
        mesh = Mesh(name, material)
        self.by_name[name] = mesh
        return mesh


def smooth_profile(levels, steps):
    if steps <= 1 or len(levels) < 3:
        return levels
    source = np.asarray(levels, dtype=float)
    refined = []
    for i in range(len(source) - 1):
        p0 = source[max(0, i - 1)]
        p1 = source[i]
        p2 = source[i + 1]
        p3 = source[min(len(source) - 1, i + 2)]
        for sample in range(steps):
            t = sample / steps
            t2, t3 = t * t, t * t * t
            q = .5 * ((2 * p1) + (-p0 + p2) * t +
                      (2*p0 - 5*p1 + 4*p2 - p3) * t2 +
                      (-p0 + 3*p1 - 3*p2 + p3) * t3)
            q[0] = p1[0] + (p2[0] - p1[0]) * t
            refined.append(tuple(q))
    refined.append(tuple(source[-1]))
    return refined


def horizontal_loft(mesh: Mesh, levels, rx, rz, exponent=0.72, segments=64,
                    profile_steps=1, u_repeat=1.0, v_repeat=1.0):
    """Rounded horizontal body with smooth sampled rings along Y."""
    levels = smooth_profile(levels, profile_steps)
    rings = []
    for y, scale, z_shift in levels:
        ring = []
        for i in range(segments):
            a = 2.0 * math.pi * i / segments
            x = rx * scale * signed_power(math.cos(a), exponent)
            z = z_shift + rz * scale * signed_power(math.sin(a), exponent)
            ring.append(mesh.vertex((x, y, z), (i / segments * u_repeat, y * v_repeat)))
        rings.append(ring)
    for low, high in zip(rings, rings[1:]):
        for i in range(segments):
            j = (i + 1) % segments
            mesh.tri(low[i], high[i], low[j])
            mesh.tri(low[j], high[i], high[j])
    bottom = mesh.vertex((0.0, levels[0][0], levels[0][2]))
    top = mesh.vertex((0.0, levels[-1][0], levels[-1][2]))
    for i in range(segments):
        j = (i + 1) % segments
        mesh.tri(bottom, rings[0][i], rings[0][j])
        mesh.tri(top, rings[-1][j], rings[-1][i])


def loft_profile_at(levels, y):
    if y <= levels[0][0]:
        return float(levels[0][1]), float(levels[0][2])
    if y >= levels[-1][0]:
        return float(levels[-1][1]), float(levels[-1][2])
    for low, high in zip(levels, levels[1:]):
        if low[0] <= y <= high[0]:
            t = (y - low[0]) / max(1e-9, high[0] - low[0])
            return (float(low[1] + (high[1] - low[1]) * t),
                    float(low[2] + (high[2] - low[2]) * t))
    raise ValueError(f"Could not sample loft at y={y}")


def horizontal_loft_surface_z(levels, rx, rz, exponent, x, y, side):
    scale, center_z = loft_profile_at(levels, y)
    half_width = max(1e-8, rx * scale)
    x_ratio = min(.999999, max(0.0, abs(x) / half_width))
    cosine = x_ratio ** (1.0 / exponent)
    sine = math.sqrt(max(0.0, 1.0 - cosine * cosine))
    return center_z + side * rz * scale * signed_power(sine, exponent)


def seat_cushion_surface(mesh: Mesh, segments=44):
    """Contoured seat with a shallow seating dish and a waterfall front edge."""
    rx, rz = .326, .269
    grid = []
    for j in range(segments + 1):
        v = -1.0 + 2.0 * j / segments
        row = []
        for i in range(segments + 1):
            u = -1.0 + 2.0 * i / segments
            radial = max(abs(u), abs(v))
            angle = math.atan2(v, u)
            x = rx * radial * signed_power(math.cos(angle), .58)
            z = rz * radial * signed_power(math.sin(angle), .58)
            center_dip = .012 * math.exp(-((x / .205) ** 2 + ((z - .015) / .17) ** 2) * 1.2)
            side_bolster = .007 * abs(u) ** 5
            front = min(1.0, max(0.0, (-z - .155) / .10))
            front = front * front * (3.0 - 2.0 * front)
            y = .137 - center_dip + side_bolster - .030 * front
            row.append(mesh.vertex((x, y, z), ((u + 1) * 1.5, (v + 1) * 1.5)))
        grid.append(row)

    for j in range(segments):
        for i in range(segments):
            p00, p10 = grid[j][i], grid[j][i + 1]
            p01, p11 = grid[j + 1][i], grid[j + 1][i + 1]
            mesh.tri(p00, p01, p10)
            mesh.tri(p10, p01, p11)

    boundary = []
    boundary.extend(grid[0][i] for i in range(segments + 1))
    boundary.extend(grid[j][segments] for j in range(1, segments + 1))
    boundary.extend(grid[segments][i] for i in range(segments - 1, -1, -1))
    boundary.extend(grid[j][0] for j in range(segments - 1, 0, -1))
    top_points = [np.asarray(mesh.p[index], dtype=float) for index in boundary]
    rings = [boundary]
    for scale, profile in [(0.994, 0.70), (0.958, 0.25), (0.88, 0.0)]:
        ring = []
        for p in top_points:
            x, y, z = p
            if profile == .70:
                ring_y = y - .008
            elif profile == .25:
                ring_y = .026 + max(0.0, y - .026) * .36
            else:
                ring_y = .016
            ring.append(mesh.vertex((x * scale, ring_y, z * scale),
                                    ((x / (2 * rx) + .5) * 3, (z / (2 * rz) + .5) * 3)))
        rings.append(ring)

    count = len(boundary)
    for upper, lower in zip(rings, rings[1:]):
        for i in range(count):
            j = (i + 1) % count
            mesh.tri(upper[i], upper[j], lower[i])
            mesh.tri(upper[j], lower[j], lower[i])
    bottom_center = mesh.vertex((0.0, .015, 0.0), (.5, .5))
    for i in range(count):
        j = (i + 1) % count
        mesh.tri(bottom_center, rings[-1][i], rings[-1][j])
    return [mesh.p[index] for index in rings[2]]


def rounded_block(mesh: Mesh, size, center=(0, 0, 0), bevel=0.018, exponent=0.68,
                  segments=40, profile_steps=2):
    w, h, d = size
    cx, cy, cz = center
    b = min(bevel, w * 0.24, h * 0.24, d * 0.24)
    levels = [
        (cy - h / 2, 0.82, cz),
        (cy - h / 2 + b * 0.55, 0.96, cz),
        (cy - h / 2 + b, 1.0, cz),
        (cy + h / 2 - b, 1.0, cz),
        (cy + h / 2 - b * 0.55, 0.96, cz),
        (cy + h / 2, 0.82, cz),
    ]
    refined_levels = smooth_profile(levels, profile_steps)
    horizontal_loft(mesh, refined_levels, w / 2, d / 2, exponent, segments)
    if cx:
        start = len(mesh.p) - (len(refined_levels) * segments + 2)
        for i in range(start, len(mesh.p)):
            x, y, z = mesh.p[i]
            mesh.p[i] = (x + cx, y, z)


def cylinder_between(mesh: Mesh, start, end, radius, segments=48, radius_end=None):
    p0, p1 = np.asarray(start, dtype=float), np.asarray(end, dtype=float)
    direction = unit(p1 - p0)
    if np.linalg.norm(direction) < 1e-9:
        return
    reference = np.array([0.0, 1.0, 0.0]) if abs(direction[1]) < 0.92 else np.array([0.0, 0.0, 1.0])
    e1 = unit(np.cross(reference, direction))
    e2 = unit(np.cross(direction, e1))
    r1 = radius if radius_end is None else radius_end
    low, high = [], []
    for i in range(segments):
        a = 2.0 * math.pi * i / segments
        radial = e1 * math.cos(a) + e2 * math.sin(a)
        low.append(mesh.vertex(p0 + radial * radius, (i / segments, 0)))
        high.append(mesh.vertex(p1 + radial * r1, (i / segments, 1)))
    for i in range(segments):
        j = (i + 1) % segments
        mesh.tri(low[i], low[j], high[i])
        mesh.tri(low[j], high[j], high[i])
    c0 = mesh.vertex(p0)
    c1 = mesh.vertex(p1)
    for i in range(segments):
        j = (i + 1) % segments
        mesh.tri(c0, low[j], low[i])
        mesh.tri(c1, high[i], high[j])


def tube_path(mesh: Mesh, points, radius, segments=14, closed=False):
    pts = [np.asarray(p, dtype=float) for p in points]
    if len(pts) < 2:
        return
    if closed and np.linalg.norm(pts[0] - pts[-1]) < 1e-7:
        pts.pop()
    rings = []
    previous = None
    for i, point in enumerate(pts):
        before = pts[i - 1] if i > 0 else (pts[-1] if closed else pts[0])
        after = pts[(i + 1) % len(pts)] if (i + 1 < len(pts) or closed) else pts[-1]
        tangent = unit(after - before)
        if np.linalg.norm(tangent) < 1e-7:
            tangent = unit(after - point)
        if previous is None:
            ref = np.array([1.0, 0.0, 0.0]) if abs(tangent[0]) < 0.88 else np.array([0.0, 0.0, 1.0])
            e1 = unit(ref - tangent * np.dot(ref, tangent))
        else:
            e1 = unit(previous - tangent * np.dot(previous, tangent))
            if np.linalg.norm(e1) < 1e-7:
                e1 = unit(np.cross(tangent, [0, 1, 0]))
        e2 = unit(np.cross(tangent, e1))
        previous = e1
        ring = []
        for j in range(segments):
            a = 2.0 * math.pi * j / segments
            pos = point + radius * (e1 * math.cos(a) + e2 * math.sin(a))
            ring.append(mesh.vertex(pos, (j / segments, i / max(1, len(pts) - 1))))
        rings.append(ring)
    steps = len(rings) if closed else len(rings) - 1
    for i in range(steps):
        ni = (i + 1) % len(rings)
        for j in range(segments):
            nj = (j + 1) % segments
            mesh.tri(rings[i][j], rings[i][nj], rings[ni][j])
            mesh.tri(rings[i][nj], rings[ni][nj], rings[ni][j])
    if not closed:
        a = mesh.vertex(pts[0])
        b = mesh.vertex(pts[-1])
        for j in range(segments):
            nj = (j + 1) % segments
            mesh.tri(a, rings[0][nj], rings[0][j])
            mesh.tri(b, rings[-1][j], rings[-1][nj])


def star_spoke(mesh: Mesh, segments=48, profile_steps=5):
    """Tapered, softly rounded radial arm, running from the hub along local +Z."""
    rings = []
    profile = smooth_profile([
        (0.00, 0.088, 0.066, 0.000),
        (0.055, 0.083, 0.062, -0.004),
        (0.245, 0.057, 0.046, -0.014),
        (0.315, 0.048, 0.040, -0.017),
    ], profile_steps)
    for z, width, height, y in profile:
        ring = []
        for i in range(segments):
            a = 2 * math.pi * i / segments
            x = width / 2 * signed_power(math.cos(a), 0.55)
            yy = y + height / 2 * signed_power(math.sin(a), 0.55)
            ring.append(mesh.vertex((x, yy, z), (i / segments, z)))
        rings.append(ring)
    for low, high in zip(rings, rings[1:]):
        for i in range(segments):
            j = (i + 1) % segments
            mesh.tri(low[i], low[j], high[i])
            mesh.tri(low[j], high[j], high[i])
    ca = mesh.vertex((0, 0, 0))
    cb = mesh.vertex((0, -0.017, 0.315))
    for i in range(segments):
        j = (i + 1) % segments
        mesh.tri(ca, rings[0][j], rings[0][i])
        mesh.tri(cb, rings[-1][i], rings[-1][j])


def bezier(p0, p1, p2, p3, count=14):
    a, b, c, d = map(lambda p: np.asarray(p, dtype=float), (p0, p1, p2, p3))
    pts = []
    for i in range(count + 1):
        t = i / count
        s = 1 - t
        pts.append(s**3 * a + 3 * s**2 * t * b + 3 * s * t**2 * c + t**3 * d)
    return pts


def build_chair_geometry(low_poly=False):
    meshes = Meshes()
    detail = .50 if low_poly else 1.0

    def block(*args, **kwargs):
        args = list(args)
        segments = args[5] if len(args) > 5 else kwargs.get("segments", 40)
        profile_steps_arg = args[6] if len(args) > 6 else kwargs.get("profile_steps", 2)
        scaled_segments = max(18, round(segments * detail))
        scaled_profile_steps = max(2, round(profile_steps_arg * detail))
        if len(args) > 5:
            args[5] = scaled_segments
        else:
            kwargs["segments"] = scaled_segments
        if len(args) > 6:
            args[6] = scaled_profile_steps
        else:
            kwargs["profile_steps"] = scaled_profile_steps
        rounded_block(*args, **kwargs)

    def cylinder(mesh, start, end, radius, segments=48, radius_end=None):
        cylinder_between(mesh, start, end, radius, max(16, round(segments * detail)), radius_end)

    def tube(mesh, points, radius, segments=14, closed=False):
        tube_path(mesh, points, radius, max(6, round(segments * detail)), closed)

    def curve_count(value, minimum=8):
        return max(minimum, round(value * detail))

    profile_steps = max(2, round(4 * detail))
    cushion_segments = max(60, round(120 * detail))

    m = meshes.add("SeatPan", "polymer")
    block(m, (0.65, 0.048, 0.57), (0, 0, 0), 0.026, 0.70, 64)

    m = meshes.add("SeatCushion", "fabric")
    seat_piping_path = seat_cushion_surface(m, max(32, round(48 * detail)))

    m = meshes.add("SeatPiping", "stitch")
    tube(m, seat_piping_path, 0.0016, 10, closed=True)

    m = meshes.add("TiltHousing", "polymer")
    block(m, (0.31, 0.075, 0.29), (0, -0.080, 0.035), 0.021, .68, 56)
    cylinder(m, (-0.22, -0.085, 0.04), (0.22, -0.085, 0.04), 0.035, 48)

    m = meshes.add("TiltLever", "steel")
    tube(m, [(0.18, -0.055, 0.00), (0.24, -0.080, 0.015),
             (0.31, -0.110, 0.025), (0.36, -0.105, 0.025)], 0.007, 16)
    block(m, (0.045, 0.026, 0.055), (0.36, -0.105, 0.025), .011, .68, 40)

    m = meshes.add("ArmSupport", "polymer")
    block(m, (0.044, 0.235, 0.068), (0, 0.098, 0.005), 0.016, .68, 52)
    block(m, (0.092, 0.030, 0.092), (-0.012, 0.010, 0.010), .010, .70, 48)

    m = meshes.add("ArmPad", "polymer")
    block(m, (0.122, 0.045, 0.292), (0, 0.266, -0.005), .021, .72, 64)

    m = meshes.add("BackCushion", "fabric")
    levels = [
        (0.020, .46, .008), (0.060, .67, .014), (0.115, .86, .026),
        (0.205, .96, .040), (0.335, 1.00, .056), (0.465, .995, .071),
        (0.585, .965, .087), (0.690, .875, .103), (0.775, .70, .116),
        (0.825, .46, .125), (0.846, .16, .130),
    ]
    back_profile = smooth_profile(levels, profile_steps)
    horizontal_loft(m, back_profile, .288, .067, .73, cushion_segments,
                    profile_steps=1, u_repeat=3.0, v_repeat=3.0)

    m = meshes.add("BackFrame", "polymer")
    for side in (-1, 1):
        pts = []
        for y in np.linspace(.025, .825, curve_count(52, 28)):
            scale, _center = loft_profile_at(back_profile, float(y))
            x = side * .93 * .288 * scale
            z = horizontal_loft_surface_z(back_profile, .288, .067, .73, x, float(y), 1) + .009
            pts.append((x, float(y), z))
        tube(m, pts, .009, 18)
    cross_y = .31
    cross_scale, _cross_center = loft_profile_at(back_profile, cross_y)
    cross_width = .88 * .288 * cross_scale
    crossbar = []
    for x in np.linspace(-cross_width, cross_width, 13):
        z = horizontal_loft_surface_z(back_profile, .288, .067, .73, float(x), cross_y, 1) + .008
        crossbar.append((float(x), cross_y, z))
    tube(m, crossbar, .008, 14)

    m = meshes.add("BackSeams", "stitch")
    for side, across in [(-1, .78), (1, .78), (-1, .43), (1, .43)]:
        pts = []
        for y in np.linspace(.12, .73, curve_count(36, 20)):
            scale, _center = loft_profile_at(back_profile, float(y))
            x = side * across * .288 * scale
            z = horizontal_loft_surface_z(back_profile, .288, .067, .73, x, float(y), -1) - .001
            pts.append((x, float(y), z))
        tube(m, pts, .0014 if across > .5 else .0011, 8)

    m = meshes.add("LumbarPad", "fabric")
    block(m, (.338, .066, .034), (0, 0, 0), .026, .84, 64)

    m = meshes.add("Headrest", "fabric")
    block(m, (.340, .108, .092), (0, 0, 0), .036, .73, 64)

    m = meshes.add("HeadrestRails", "steel")
    for side in (-1, 1):
        cylinder(m, (side*.088, .710, .160), (side*.088, .878, .160), .009, 40, .008)
        block(m, (.026, .022, .024), (side*.088, .765, .160), .007, .68, 40)

    m = meshes.add("HeadrestSlideRails", "steel")
    for side in (-1, 1):
        # The slider lives under HeadrestSlide, whose center is already 0.105 m behind
        # the hinge. Keep its local Z offset small so it nests inside the fixed rails.
        cylinder(m, (side*.088, -.168, .052), (side*.088, .018, .052), .006, 32, .0055)

    m = meshes.add("GasOuter", "steel")
    cylinder(m, (0, -.15, 0), (0, .15, 0), .052, 32, .049)
    m = meshes.add("GasRod", "steel")
    cylinder(m, (0, -.03, 0), (0, .03, 0), .026, 28, .025)

    m = meshes.add("StarHub", "polymer")
    cylinder(m, (0, -.030, 0), (0, .030, 0), .080, 32, .073)
    m = meshes.add("StarSpoke", "polymer")
    star_spoke(m, max(24, round(48 * detail)), max(2, round(5 * detail)))

    m = meshes.add("CasterFork", "polymer")
    for side in (-1, 1):
        tube(m, [(side*.043, 0, 0.004), (side*.043, -.018, .010),
                 (side*.043, -.045, 0)], .009, 10)
    tube(m, [(-.043, -.045, 0), (0, -.050, 0), (.043, -.045, 0)], .009, 10)

    m = meshes.add("WheelTire", "rubber")
    cylinder(m, (-.014, 0, 0), (.014, 0, 0), .056, 64)
    m = meshes.add("WheelHub", "steel")
    cylinder(m, (-.0165, 0, 0), (.0165, 0, 0), .025, 48)
    return meshes


class SceneNodes:
    def __init__(self):
        self.nodes: list[dict] = []

    def add(self, name, parent=None, mesh=None, translation=None, rotation=None, scale=None):
        node = {"name": name}
        if mesh is not None:
            node["mesh_name"] = mesh
        if translation is not None:
            node["translation"] = [float(x) for x in translation]
        if rotation is not None:
            node["rotation"] = [float(x) for x in rotation]
        if scale is not None:
            node["scale"] = [float(x) for x in scale]
        node["children"] = []
        index = len(self.nodes)
        self.nodes.append(node)
        if parent is not None:
            self.nodes[parent]["children"].append(index)
        return index


def quat_y(angle):
    return [0.0, math.sin(angle / 2), 0.0, math.cos(angle / 2)]


def chair_nodes(meshes: Meshes):
    ns = SceneNodes()
    root = ns.add("OfficeChair_R88")
    base = ns.add("CasterBase", root)
    ns.add("GasOuterCylinder", base, "GasOuter", translation=(0, .265, 0))
    ns.add("StarHubNode", base, "StarHub", translation=(0, .13, 0))
    for i in range(5):
        angle = math.radians(i * 72)
        ns.add(f"StarSpoke_{i+1}", base, "StarSpoke", translation=(0, .13, 0), rotation=quat_y(angle))
    for i in range(5):
        angle = math.radians(i * 72)
        radius = .315
        x, z = math.sin(angle) * radius, math.cos(angle) * radius
        caster = ns.add(f"CasterYaw_{i+1}", base, translation=(x, .102, z), rotation=quat_y(angle))
        ns.add(f"CasterFork_{i+1}", caster, "CasterFork")
        for side, tag in [(-1, "L"), (1, "R")]:
            spin = ns.add(f"WheelSpin_{i+1}_{tag}", caster, translation=(side*.026, -.058, 0))
            ns.add(f"WheelTire_{i+1}_{tag}", spin, "WheelTire")
            ns.add(f"WheelHub_{i+1}_{tag}", spin, "WheelHub")

    rod = ns.add("PistonRod", root, translation=(0, .36, 0))
    ns.add("PistonRodMesh", rod, "GasRod")

    height = ns.add("HeightSlide", root, translation=(0, .39, 0))
    swivel = ns.add("SwivelPivot", height)
    ns.add("SeatTiltMechanism", swivel, "TiltHousing")
    ns.add("SeatPanMesh", swivel, "SeatPan", translation=(0, -.005, 0))
    ns.add("SeatCushionMesh", swivel, "SeatCushion", translation=(0, .035, 0))
    ns.add("SeatPipingMesh", swivel, "SeatPiping", translation=(0, .035, 0))
    ns.add("TiltControlLever", swivel, "TiltLever")
    for side, tag in [(-1, "L"), (1, "R")]:
        arm = ns.add(f"ArmrestHeight_{tag}", swivel, translation=(side*.392, .018, -.012))
        ns.add(f"ArmSupport_{tag}", arm, "ArmSupport")
        ns.add(f"ArmPad_{tag}", arm, "ArmPad")

    hinge = ns.add("BackHinge", swivel, translation=(0, .12, .245))
    ns.add("BackFrameMesh", hinge, "BackFrame")
    ns.add("BackCushionMesh", hinge, "BackCushion")
    ns.add("BackSeamsMesh", hinge, "BackSeams")
    lumbar = ns.add("LumbarSlide", hinge, translation=(0, .31, -.005))
    ns.add("LumbarSupportPad", lumbar, "LumbarPad")
    ns.add("HeadrestSupportRails", hinge, "HeadrestRails")
    head = ns.add("HeadrestSlide", hinge, translation=(0, .880, .105))
    ns.add("HeadrestSliderRails", head, "HeadrestSlideRails")
    ns.add("AdjustableHeadrest", head, "Headrest")
    return ns.nodes


def matrix_for(node):
    t = np.eye(4)
    if "translation" in node:
        t[:3, 3] = node["translation"]
    if "rotation" in node:
        x, y, z, w = node["rotation"]
        qmat = np.array([
            [1-2*y*y-2*z*z, 2*x*y-2*z*w, 2*x*z+2*y*w],
            [2*x*y+2*z*w, 1-2*x*x-2*z*z, 2*y*z-2*x*w],
            [2*x*z-2*y*w, 2*y*z+2*x*w, 1-2*x*x-2*y*y],
        ])
        t[:3, :3] = qmat
    if "scale" in node:
        t[:3, :3] = t[:3, :3] @ np.diag(node["scale"])
    return t


def flatten_chair(nodes, meshes, root_translation=(0, 0, 0), root_rotation=0.0):
    output: dict[str, Mesh] = {}
    root_t = np.eye(4)
    root_t[:3, 3] = root_translation
    if root_rotation:
        root_t[:3, :3] = matrix_for({"rotation": quat_y(root_rotation)})[:3, :3]

    def visit(index, parent_matrix):
        node = nodes[index]
        current = parent_matrix @ matrix_for(node)
        mesh_name = node.get("mesh_name")
        if mesh_name:
            source = meshes.by_name[mesh_name]
            transformed = source.copy_transformed(current)
            if source.material not in output:
                output[source.material] = Mesh(f"OfficeChair_R88_{source.material}", source.material)
            target = output[source.material]
            offset = len(target.p)
            target.p.extend(transformed.p)
            target.uv.extend(transformed.uv)
            target.f.extend((a + offset, b + offset, c + offset) for a, b, c in transformed.f)
        for child in node.get("children", []):
            visit(child, current)

    visit(0, root_t)
    return output


def fabric_maps():
    size = 1024
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    x_phase, y_phase = xx % 16.0, yy % 16.0
    cell_x, cell_y = xx // 16, yy // 16
    warp_over = ((cell_x + cell_y) % 2) == 0
    warp_ridge = np.cos((x_phase - 8.0) * (math.pi / 14.0))
    weft_ridge = np.cos((y_phase - 8.0) * (math.pi / 14.0))
    yarn = np.where(warp_over, warp_ridge, weft_ridge)
    crossing = np.sin(x_phase * math.pi / 8.0) * np.sin(y_phase * math.pi / 8.0)
    filament = (np.sin(xx * math.pi / 2.0) + np.sin(yy * math.pi / 2.0)) * .30
    shade = yarn * 1.6 + crossing * .55 + filament
    rgb = np.stack([64.0 + shade, 76.0 + shade, 79.0 + shade], axis=-1)
    color = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")

    relief = (warp_ridge * warp_over + weft_ridge * ~warp_over) * .042 + crossing * .006
    slope_y, slope_x = np.gradient(relief)
    nx, ny = -slope_x * 5.0, -slope_y * 5.0
    nz = np.ones_like(nx)
    norm = np.sqrt(nx * nx + ny * ny + nz * nz)
    normal_rgb = np.stack([
        nx / norm * 127.0 + 128.0,
        ny / norm * 127.0 + 128.0,
        nz / norm * 127.0 + 128.0,
    ], axis=-1)
    normal = Image.fromarray(np.clip(normal_rgb, 0, 255).astype(np.uint8), "RGB")
    import io
    a, b = io.BytesIO(), io.BytesIO()
    color.save(a, format="PNG", optimize=True)
    normal.save(b, format="PNG", optimize=True)
    return a.getvalue(), b.getvalue()


def materials_and_textures(gltf, append_bytes):
    color_png, normal_png = fabric_maps()
    image_indices = []
    for name, raw in [("R88 tecido trançado petróleo", color_png), ("R88 microfibra normal", normal_png)]:
        offset, length = append_bytes(raw)
        view = len(gltf.setdefault("bufferViews", []))
        gltf["bufferViews"].append({"buffer": 0, "byteOffset": offset, "byteLength": length})
        image = len(gltf.setdefault("images", []))
        gltf["images"].append({"name": name, "bufferView": view, "mimeType": "image/png"})
        image_indices.append(image)
    sampler_index = len(gltf.setdefault("samplers", []))
    gltf["samplers"].append({"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497})
    textures = []
    for image_index, name in zip(image_indices, ["R88 trama de tecido", "R88 relevo de microfibra"]):
        idx = len(gltf.setdefault("textures", []))
        gltf["textures"].append({"name": name, "sampler": sampler_index, "source": image_index})
        textures.append(idx)
    definitions = {
        "fabric": ("R88 tecido executivo petróleo", [1, 1, 1, 1], 0.0, .88),
        "fabric_accent": ("R88 tecido lombar reforçado", [.09, .16, .17, 1], 0.0, .90),
        "stitch": ("R88 pesponto cinza grafite", [.12, .14, .145, 1], 0.0, .82),
        "polymer": ("R88 polímero grafite acetinado", [.045, .052, .054, 1], .12, .52),
        "steel": ("R88 aço escovado", [.47, .54, .55, 1], .78, .29),
        "rubber": ("R88 poliuretano preto", [.018, .022, .023, 1], .0, .82),
    }
    indices = {}
    for key, (name, color, metal, rough) in definitions.items():
        pbr = {"baseColorFactor": color, "metallicFactor": metal, "roughnessFactor": rough}
        material = {"name": name, "pbrMetallicRoughness": pbr, "doubleSided": False}
        if key == "fabric":
            pbr["baseColorTexture"] = {"index": textures[0]}
            material["normalTexture"] = {"index": textures[1], "scale": .68}
        gltf.setdefault("materials", []).append(material)
        indices[key] = len(gltf["materials"]) - 1
    return indices


class BinaryBuilder:
    def __init__(self, gltf, raw):
        self.gltf = gltf
        self.data = bytearray(raw)

    def append(self, data):
        while len(self.data) % 4:
            self.data.append(0)
        offset = len(self.data)
        self.data.extend(data)
        return offset, len(data)

    def add_accessor(self, values, fmt, component_type, kind, target, include_bounds=False):
        pack = struct.Struct("<" + fmt)
        raw = bytearray()
        if kind == "SCALAR":
            for value in values:
                raw.extend(pack.pack(value))
        else:
            for value in values:
                raw.extend(pack.pack(*value))
        offset, length = self.append(raw)
        view = len(self.gltf.setdefault("bufferViews", []))
        desc = {"buffer": 0, "byteOffset": offset, "byteLength": length}
        if target:
            desc["target"] = target
        self.gltf["bufferViews"].append(desc)
        count = len(values)
        accessor = {"bufferView": view, "componentType": component_type, "count": count, "type": kind}
        if include_bounds and count:
            rows = np.asarray(values)
            accessor["min"] = [float(v) for v in rows.min(axis=0)]
            accessor["max"] = [float(v) for v in rows.max(axis=0)]
        idx = len(self.gltf.setdefault("accessors", []))
        self.gltf["accessors"].append(accessor)
        return idx

    def add_mesh(self, name, mesh, material_index):
        if not mesh.p or not mesh.f:
            raise ValueError(f"Empty mesh: {name}")
        normals = np.zeros((len(mesh.p), 3), dtype=np.float64)
        points = np.asarray(mesh.p, dtype=np.float64)
        for a, b, c in mesh.f:
            normal = np.cross(points[b] - points[a], points[c] - points[a])
            normals[a] += normal
            normals[b] += normal
            normals[c] += normal
        normals = np.asarray([unit(n) for n in normals], dtype=np.float32)
        positions = np.asarray(mesh.p, dtype=np.float32)
        texcoords = np.asarray(mesh.uv, dtype=np.float32)
        if len(mesh.p) > 65535:
            index_type, index_format = 5125, "I"
        else:
            index_type, index_format = 5123, "H"
        pos = self.add_accessor(positions.tolist(), "3f", 5126, "VEC3", 34962, True)
        nor = self.add_accessor(normals.tolist(), "3f", 5126, "VEC3", 34962)
        uv = self.add_accessor(texcoords.tolist(), "2f", 5126, "VEC2", 34962)
        ind = self.add_accessor([v for face in mesh.f for v in face], index_format, index_type, "SCALAR", 34963)
        return {"name": name, "primitives": [{"attributes": {"POSITION": pos, "NORMAL": nor, "TEXCOORD_0": uv}, "indices": ind, "material": material_index, "mode": 4}]}


def read_source_accessor(gltf, data, accessor_id):
    accessor = gltf["accessors"][accessor_id]
    view = gltf["bufferViews"][accessor["bufferView"]]
    component = accessor["componentType"]
    kind = accessor["type"]
    numpy_type = {5121: np.dtype("u1"), 5123: np.dtype("<u2"), 5125: np.dtype("<u4"), 5126: np.dtype("<f4")}[component]
    width = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[kind]
    offset = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    stride = view.get("byteStride", numpy_type.itemsize * width)
    if width == 1:
        values = np.ndarray((accessor["count"],), dtype=numpy_type, buffer=data, offset=offset, strides=(stride,))
    else:
        values = np.ndarray((accessor["count"], width), dtype=numpy_type, buffer=data, offset=offset, strides=(stride, numpy_type.itemsize))
    return values.copy()


def remove_original_chair_underframes(gltf, binary, floor_rows):
    """Drop only the baked under-seat metal and wheel triangles in the known chair cells."""
    rows = [-8.0, -4.0, 0.0, 4.0, 8.0]
    depths = [9.6, 5.8, 2.0, -1.0]
    totals = {floor["label"]: {"Black": 0, "Steel": 0} for floor in floor_rows}
    targets = []
    for node in gltf["nodes"]:
        name = node.get("name", "")
        for floor in floor_rows:
            if not name.startswith(floor["label"] + "_"):
                continue
            if name.endswith("_Black") or name.endswith("_Steel"):
                targets.append((floor, node, name.rsplit("_", 1)[1]))
                break
    processed_meshes = set()
    for floor, node, category in targets:
        mesh_id = node["mesh"]
        key = (mesh_id, category)
        if key in processed_meshes:
            continue
        processed_meshes.add(key)
        mesh = gltf["meshes"][node["mesh"]]
        for primitive in mesh.get("primitives", []):
            if "indices" not in primitive or primitive.get("mode", 4) != 4:
                continue
            positions = read_source_accessor(gltf, binary.data, primitive["attributes"]["POSITION"])
            old_indices = read_source_accessor(gltf, binary.data, primitive["indices"]).astype(np.int64).reshape(-1, 3)
            triangle_points = positions[old_indices]
            remove = np.zeros(len(old_indices), dtype=bool)
            y_min = triangle_points[:, :, 1].min(axis=1)
            y_max = triangle_points[:, :, 1].max(axis=1)
            below_seat = (y_min >= -0.035) & (y_max <= 0.455)
            for x in rows:
                for z in depths:
                    inside = (
                        (np.abs(triangle_points[:, :, 0] - x).max(axis=1) <= .435)
                        & (np.abs(triangle_points[:, :, 2] - z).max(axis=1) <= .435)
                    )
                    remove |= below_seat & inside
            count = int(remove.sum())
            if count:
                kept = old_indices[~remove].reshape(-1)
                max_index = int(kept.max()) if len(kept) else 0
                component_type, fmt = (5125, "I") if max_index > 65535 else (5123, "H")
                primitive["indices"] = binary.add_accessor(kept.tolist(), fmt, component_type, "SCALAR", 34963)
            floor_users = set()
            for user in gltf["nodes"]:
                user_name = user.get("name", "")
                if user.get("mesh") != mesh_id or not user_name.endswith("_" + category):
                    continue
                for row in floor_rows:
                    if user_name.startswith(row["label"] + "_"):
                        floor_users.add(row["label"])
                        break
            for label in floor_users:
                totals[label][category] += count
    for floor, counts in totals.items():
        if counts["Black"] == 0 or counts["Steel"] == 0:
            raise ValueError(f"Could not isolate original chair underframes on {floor}: {counts}")
    return totals


def encode_glb(gltf, bin_data, path):
    gltf["buffers"][0]["byteLength"] = len(bin_data)
    while len(bin_data) % 4:
        bin_data += b"\x00"
    raw_json = json.dumps(gltf, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    raw_json += b" " * ((-len(raw_json)) % 4)
    total = 12 + 8 + len(raw_json) + 8 + len(bin_data)
    data = struct.pack("<4sII", b"glTF", 2, total)
    data += struct.pack("<I4s", len(raw_json), b"JSON") + raw_json
    data += struct.pack("<I4s", len(bin_data), b"BIN\x00") + bin_data
    path.write_bytes(data)


def active_scene_nodes(gltf):
    scene = gltf["scenes"][gltf.get("scene", 0)]
    seen, stack = set(), list(scene["nodes"])
    while stack:
        index = stack.pop()
        if index in seen:
            continue
        seen.add(index)
        stack.extend(gltf["nodes"][index].get("children", []))
    return seen


def gltf_for_standalone(meshes, nodes, material_indices, binary):
    gltf = {
        "asset": {"version": "2.0", "generator": "Poeira e Abrigo / chair R88 builder"},
        "scene": 0, "scenes": [{"name": "Cadeira executiva ergonômica", "nodes": [0]}],
        "nodes": [], "meshes": [], "materials": [], "textures": [], "images": [], "samplers": [],
        "accessors": [], "bufferViews": [], "buffers": [{"byteLength": 0}],
    }
    material_indices.update(materials_and_textures(gltf, binary.append))
    mesh_ids = {}
    for name, mesh in meshes.by_name.items():
        gltf["meshes"].append(binary.add_mesh(name, mesh, material_indices[mesh.material]))
        mesh_ids[name] = len(gltf["meshes"]) - 1
    for original in nodes:
        node = {k: v for k, v in original.items() if k != "mesh_name"}
        if "mesh_name" in original:
            node["mesh"] = mesh_ids[original["mesh_name"]]
        gltf["nodes"].append(node)
    return gltf


def append_chair_to_tower(source_path, output_path, meshes, nodes, floor_rows):
    data = source_path.read_bytes()
    if data[:4] != b"glTF":
        raise ValueError("R86 source is not a GLB")
    json_length = struct.unpack_from("<I", data, 12)[0]
    gltf = json.loads(data[20:20 + json_length])
    bin_length = struct.unpack_from("<I", data, 20 + json_length)[0]
    bin_start = 28 + json_length
    raw_bin = data[bin_start:bin_start + bin_length]
    binary = BinaryBuilder(gltf, raw_bin)
    material_indices = materials_and_textures(gltf, binary.append)
    underframes_removed = remove_original_chair_underframes(gltf, binary, floor_rows)
    chair_mesh_indices = {}
    rows = [-8.0, -4.0, 0.0, 4.0, 8.0]
    depths = [9.6, 5.8, 2.0, -1.0]
    floor_meshes = []
    for floor in floor_rows:
        merged = {}
        for z in depths:
            for x in rows:
                chair_parts = flatten_chair(nodes, meshes, (x, 0, z))
                for material, part in chair_parts.items():
                    if material not in merged:
                        merged[material] = Mesh(f"R88_{floor['label']}_{material}", material)
                    target = merged[material]
                    offset = len(target.p)
                    target.p.extend(part.p)
                    target.uv.extend(part.uv)
                    target.f.extend((a + offset, b + offset, c + offset) for a, b, c in part.f)
        primitives = []
        for material, aggregate in merged.items():
            mesh_data = binary.add_mesh(f"R88 {floor['label']} chairs {material}", aggregate, material_indices[material])
            primitives.extend(mesh_data["primitives"])
        gltf["meshes"].append({"name": f"R88 {floor['label']} ergonomic chairs", "primitives": primitives})
        floor_meshes.append(len(gltf["meshes"]) - 1)

    for floor, mesh_id in zip(floor_rows, floor_meshes):
        old_node = next((n for n in gltf["nodes"] if n.get("name") == floor["old_fabric"]), None)
        if old_node is None:
            raise ValueError(f"Missing original fabric group {floor['old_fabric']}")
        old_node.pop("mesh", None)
        new_node = {
            "name": f"{floor['label']}_OfficeChairs_R88",
            "translation": [0.0, floor["height"], 0.0],
            "mesh": mesh_id,
            "extras": {"description": "20 static ergonomic chair instances; articulated source model in the same asset folder."},
        }
        node_id = len(gltf["nodes"])
        gltf["nodes"].append(new_node)
        root_nodes = gltf["scenes"][gltf.get("scene", 0)]["nodes"]
        root_nodes.append(node_id)

    encode_glb(gltf, bytes(binary.data), output_path)
    return gltf, underframes_removed


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    meshes = build_chair_geometry()
    nodes = chair_nodes(meshes)
    chair_materials = {key: 0 for key in {mesh.material for mesh in meshes.by_name.values()}}
    chair_gltf = {
        "asset": {"version": "2.0", "generator": "Poeira e Abrigo / chair R88 builder"},
        "scene": 0, "scenes": [{"name": "Cadeira executiva ergonômica", "nodes": [0]}],
        "nodes": [], "meshes": [], "materials": [], "textures": [], "images": [], "samplers": [],
        "accessors": [], "bufferViews": [], "buffers": [{"byteLength": 0}],
    }
    chair_bin = BinaryBuilder(chair_gltf, b"")
    chair_materials = materials_and_textures(chair_gltf, chair_bin.append)
    mesh_ids = {}
    for name, mesh in meshes.by_name.items():
        chair_gltf["meshes"].append(chair_bin.add_mesh(name, mesh, chair_materials[mesh.material]))
        mesh_ids[name] = len(chair_gltf["meshes"]) - 1
    for original in nodes:
        node = {k: v for k, v in original.items() if k != "mesh_name"}
        if "mesh_name" in original:
            node["mesh"] = mesh_ids[original["mesh_name"]]
        chair_gltf["nodes"].append(node)
    encode_glb(chair_gltf, bytes(chair_bin.data), CHAIR)

    raw = SOURCE.read_bytes()
    jlength = struct.unpack_from("<I", raw, 12)[0]
    source_gltf = json.loads(raw[20:20 + jlength])
    floor_rows = []
    for node in source_gltf["nodes"]:
        name = node.get("name", "")
        if not (name.startswith("Floor_") and name.endswith("_Fabric")):
            continue
        if name == "Floor_00_Fabric":
            continue
        height = float((node.get("translation") or [0, 0, 0])[1])
        floor_rows.append({"label": name.split("_Fabric")[0], "old_fabric": name, "height": height})
    floor_rows.sort(key=lambda item: item["height"])
    if len(floor_rows) != 9:
        raise ValueError(f"Expected 9 office floors; found {len(floor_rows)}")
    tower_meshes = build_chair_geometry(low_poly=True)
    tower_nodes = chair_nodes(tower_meshes)
    tower_gltf, underframes_removed = append_chair_to_tower(
        SOURCE, TOWER, tower_meshes, tower_nodes, floor_rows
    )

    source_hash = hashlib.sha256(raw).hexdigest()
    chair_hash = hashlib.sha256(CHAIR.read_bytes()).hexdigest()
    tower_hash = hashlib.sha256(TOWER.read_bytes()).hexdigest()
    chair_report = {
        "asset_id": "commercial_office_chair", "revision_id": "88",
        "model_path": str(CHAIR.relative_to(ROOT)).replace("\\", "/"),
        "sha256": chair_hash, "bytes": CHAIR.stat().st_size,
        "source": str(SOURCE.relative_to(ROOT)).replace("\\", "/"),
        "nodes": len(chair_gltf["nodes"]), "meshes": len(chair_gltf["meshes"]),
        "features": ["altura regulável", "giro de 360 graus", "encosto reclinável", "lombar regulável", "apoios de braço ajustáveis", "cabeceira regulável com hastes de aço", "rodízios direcionais e rodas que rolam"],
        "materials": ["tecido trançado com mapa normal", "aço escovado", "polímero grafite", "poliuretano para rodas"],
        "height_range_m": [0.39, 0.53], "back_recline_max_degrees": 20,
    }
    tower_report = {
        "asset_id": "commercial_office_tower", "revision_id": "88",
        "label": "Edifício comercial — cadeiras ergonômicas R88",
        "model_path": str(TOWER.relative_to(ROOT)).replace("\\", "/"),
        "sha256": tower_hash, "bytes": TOWER.stat().st_size,
        "source_model": str(SOURCE.relative_to(ROOT)).replace("\\", "/"), "source_sha256": source_hash,
        "office_floors_updated": len(floor_rows), "chairs_added": len(floor_rows) * 20,
        "old_chair_underframe_triangles_removed": underframes_removed,
        "replacement": "The generic chair upholstery is removed from office floors 01–09 and replaced by detailed ergonomic seats, backrests, arms and mechanisms. The articulated source GLB is delivered separately.",
        "other_building_geometry_preserved": True,
        "active_scene_nodes": len(active_scene_nodes(tower_gltf)),
        "articulated_model": str(CHAIR.relative_to(ROOT)).replace("\\", "/"),
    }
    (ASSET_DIR / "cadeira_executiva_ergonomica_R88.asset.json").write_text(json.dumps(chair_report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (ASSET_DIR / "edificio_comercial_cadeiras_ergonomicas_R88.asset.json").write_text(json.dumps(tower_report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUTPUT_DIR / "build-report.json").write_text(json.dumps({"chair": chair_report, "tower": tower_report}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"chair": chair_report, "tower": tower_report}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

