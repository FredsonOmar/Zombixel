"""Build three original isometric-world rock props with Mixar/Blender bpy.

Outputs are staged under output/nature-rocks-01/staging until validation and
visual inspection pass. This script does not edit gameplay or publish assets.
"""
from __future__ import annotations

import argparse
import math
import os
import random
from pathlib import Path

import bpy
from mathutils import Vector, noise

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUT = ROOT / "output" / "nature-rocks-01" / "staging"
VARIANTS = (
    ("rock_rounded", 21, "rounded"),
    ("rock_fractured", 37, "fractured"),
    ("rock_slab", 53, "slab"),
)


def clear_scene() -> None:
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for datablocks in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
        for item in list(datablocks):
            if item.users == 0:
                datablocks.remove(item)


def make_stone_material(name: str, mesh) -> bpy.types.Material:
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    material.diffuse_color = (0.16, 0.17, 0.16, 1.0)
    material.roughness = 0.92
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.92
    color = nodes.new("ShaderNodeVertexColor")
    color.layer_name = "StoneColor"
    links.new(color.outputs["Color"], bsdf.inputs["Base Color"])
    mesh.materials.append(material)
    return material


def scalar_noise(p: Vector, detail: int = 3) -> float:
    """Sample Blender's scalar fractal noise, which is stable across processes."""
    return noise.fractal(p, 1.0, 2.0, detail)


def shape_vertex(p: Vector, kind: str, rng: random.Random) -> Vector:
    low = noise.fractal(p * 2.1, 1.0, 2.0, 4)
    mid = scalar_noise(p * 6.0)
    fine = scalar_noise(p * 15.0 + Vector((17.3, -9.1, 4.7)), 2)
    radius = 1.0 + 0.11 * low + 0.032 * mid + 0.012 * fine
    x, y, z = p.x * radius, p.y * radius, p.z * radius

    if kind == "rounded":
        x, y, z = x * 1.08 + 0.07 * z, y * 0.91 + 0.035 * x, z * 0.68
        z += 0.69
    elif kind == "fractured":
        # Deliberately uneven shoulders and a broken, less spherical profile.
        edge = 1.0 + 0.095 * math.sin(4.7 * math.atan2(y, x) + 0.5) * (0.45 + 0.55 * abs(z))
        x, y = x * 0.90 * edge, y * 0.79 * edge
        z = z * 0.78 + 0.12 * x - 0.06 * y + 0.78
        if p.z < -0.48:
            z = max(0.025, z)
    elif kind == "slab":
        # Broad, low stone with a chipped, sloping top rather than a smooth disk.
        x, y = x * 1.18 + 0.06 * y, y * 1.0
        z = z * 0.34 + 0.12 * x - 0.035 * y + 0.36
        if p.z < -0.55:
            z = max(0.02, z)
    return Vector((x, y, max(0.018, z)))


def stone_color(co: Vector, facet: float = 0.0) -> tuple[float, float, float, float]:
    broad = noise.fractal(co * 3.4, 1.0, 2.0, 4)
    grain = scalar_noise(co * 18.0 + Vector((3.2, 11.7, -5.4)), 3)
    fleck = scalar_noise(co * 42.0 + Vector((-13.1, 2.8, 19.6)), 2)
    bands = 0.035 * broad + 0.018 * grain + 0.009 * fleck + facet
    warm = 0.016 * scalar_noise(co * 3.6 + Vector((7.0, 2.0, 1.0)), 3)
    # Darker, restrained gray with mineral variation; vertex color is linear.
    return (
        max(0.035, min(0.55, 0.135 + bands + warm)),
        max(0.035, min(0.55, 0.145 + bands * 0.92 + warm * 0.52)),
        max(0.035, min(0.55, 0.15 + bands * 0.82 - warm * 0.15)),
        1.0,
    )


def build_mesh(name: str, kind: str, seed: int):
    random.seed(seed)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=1.0, location=(0.0, 0.0, 0.0))
    obj = bpy.context.object
    obj.name = name
    obj.data.name = f"{name}_mesh"
    rng = random.Random(seed)
    for vertex in obj.data.vertices:
        vertex.co = shape_vertex(vertex.co.copy(), kind, rng)
    colors = obj.data.color_attributes.new(name="StoneColor", type="BYTE_COLOR", domain="CORNER")
    for poly in obj.data.polygons:
        # Smooth normals let the medium-scale displacement read as weathering;
        # the three silhouettes remain distinct through their shape profiles.
        poly.use_smooth = True
        for loop_index in poly.loop_indices:
            vertex = obj.data.vertices[obj.data.loops[loop_index].vertex_index]
            facet = random.Random(seed * 10000 + vertex.index).uniform(-0.006, 0.006)
            colors.data[loop_index].color = stone_color(vertex.co, facet)
    make_stone_material(f"{name}_matte_mineral", obj.data)
    return obj


def setup_preview(obj, output: Path) -> None:
    bpy.ops.mesh.primitive_plane_add(size=200.0, location=(0.0, 0.0, -0.012))
    floor = bpy.context.object
    floor.name = "PreviewGround_only"
    ground = bpy.data.materials.new("PreviewGround_only")
    ground.diffuse_color = (0.22, 0.23, 0.21, 1.0)
    ground.roughness = 0.98
    floor.data.materials.append(ground)

    scene = bpy.context.scene
    scene.world = bpy.data.worlds.new("Stone preview world")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.22, 0.24, 0.25, 1.0)
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.7
    for light_name, direction, energy, size in (
        ("Stone key", (4, -6, 8), 1700, 4),
        ("Stone fill", (-5, -2, 4), 900, 5),
        ("Stone rim", (2, 6, 7), 1900, 3),
    ):
        data = bpy.data.lights.new(light_name, "AREA")
        data.energy = energy
        data.shape = "DISK"
        data.size = size
        light_obj = bpy.data.objects.new(light_name, data)
        scene.collection.objects.link(light_obj)
        light_obj.location = Vector(direction)
        light_obj.rotation_euler = (-light_obj.location).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.object.camera_add(location=(3.6, -5.1, 3.7))
    camera = bpy.context.object
    center = Vector((0.0, 0.0, 0.48))
    camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 3.2

    scene.camera = camera
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 32
    scene.render.film_transparent = False
    scene.render.resolution_x = 1000
    scene.render.resolution_y = 1000
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(output)
    scene.world.color = (0.22, 0.22, 0.22)
    scene.view_settings.view_transform = "AgX"
    scene.render.image_settings.color_mode = "RGB"
    bpy.ops.render.render(write_still=True)
    print(f"RENDER {output}: {output.exists()} {output.stat().st_size if output.exists() else 0}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args, _unknown = parser.parse_known_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)

    for name, seed, kind in VARIANTS:
        clear_scene()
        obj = build_mesh(name, kind, seed)
        blend_path = out / f"{name}.blend"
        glb_path = out / f"{name}.glb"
        render_path = out / f"{name}_preview.png"
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
        bpy.ops.export_scene.gltf(filepath=str(glb_path), export_format="GLB", use_selection=True)

        # Render a fresh import of the exact exported deliverable, not the source scene.
        clear_scene()
        bpy.ops.import_scene.gltf(filepath=str(glb_path))
        imported = next(o for o in bpy.context.scene.objects if o.type == "MESH")
        setup_preview(imported, render_path)
        print(f"BUILT {name}: GLB={glb_path.stat().st_size} bytes, render={render_path.stat().st_size} bytes")


if __name__ == "__main__":
    main()
