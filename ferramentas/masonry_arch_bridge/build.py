"""Original static masonry bridge. Run in fresh Mixar --python build.py -- --output PATH.

All geometry uses Blender Z-up, meters. Output must stay within this asset's
output directory; publishing and final validation belong to the caller.
"""
import argparse
import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OUT = ROOT / 'output/masonry-arch-bridge'
sys.dont_write_bytecode = True


def claim():
    record = json.loads((HERE / 'ownership.json').read_text(encoding='utf-8'))
    if ((record.get('asset_id'), record.get('owner')) != (
            'masonry_arch_bridge', 'fuel-market-urban-industrial-follow-on')
            or record.get('status') not in ('reserved','visual_resource_delivered_human_engine_integration_pending')):
        raise RuntimeError('Masonry bridge ownership or status changed')
    if not record.get('token'):
        raise RuntimeError('Masonry bridge ownership token missing')
    return record['token']


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def target(value):
    p = Path(value)
    p = (p if p.is_absolute() else ROOT / p).resolve()
    if not p.is_relative_to(OUT.resolve()) or p.suffix.lower() != '.glb':
        raise ValueError('Output must be a GLB inside output/masonry-arch-bridge')
    return p


def main():
    import bpy
    import bmesh
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    parser.add_argument('--report', help='Optional source and geometry report, under output/masonry-arch-bridge')
    opts = parser.parse_args(args)
    destination = target(opts.output)
    report = Path(opts.report) if opts.report else destination.with_suffix('.build.json')
    report = (report if report.is_absolute() else ROOT / report).resolve()
    if not report.is_relative_to(OUT.resolve()) or report.suffix.lower() != '.json':
        raise ValueError('Report must be a JSON file inside output/masonry-arch-bridge')
    initial_token = claim()
    spec = importlib.util.spec_from_file_location('bridge_local_masonry_helpers', ROOT / 'ferramentas/rural_chapel/build.py')
    helpers = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helpers)
    helpers.SOURCES.clear()
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    # Existing Poly Haven source records validate diffuse, roughness and GL normal hashes.
    masonry = helpers.material('Alvenaria mineral - concreto existente', (.65, .62, .56), 'concrete_floor_worn_001')
    stone = helpers.material('Cantaria mineral - concreto existente', (.7, .68, .63), 'concrete_floor_worn_001')
    cube, prism = helpers.cube, helpers.prism
    radius, outer, spring, deck_bottom = 2.5, 2.9, 1.1, 4.0
    half_width = 2.4
    segments = 32
    # Grounded end piers, both sides of the opening. No floor spans the tunnel.
    for side in (-1, 1):
        # The foot supports the arch spring; the upper pier stops outside
        # the OUTER vault radius instead of intersecting the barrel/infill.
        cube('Abutment foot', (side * 3.3, 0, spring / 2), (1.6, 4.8, spring), masonry)
        cube('Abutment upper', (side * 3.5, 0, (spring+deck_bottom)/2), (1.2, 4.8, deck_bottom-spring), masonry)
        # Short grounded approaches are included but no road network or terrain.
        cube('End transition support', (side * 4.4, 0, deck_bottom / 2), (.6, 4.8, deck_bottom), masonry)
    # Semicircular thick vault; each wedge extends the entire bridge width.
    for i in range(segments):
        a, b = math.pi * i / segments, math.pi * (i + 1) / segments
        poly = [(r * math.cos(t), spring + r * math.sin(t))
                for r, t in ((radius, a), (radius, b), (outer, b), (outer, a))]
        prism('Arch barrel wedge', poly, -half_width, half_width, 'front', stone)
        # Visible facade voussoirs extend slightly beyond the barrel faces.
        for side in (-1, 1):
            y0, y1 = ((-2.46, -2.4) if side < 0 else (2.4, 2.46))
            prism('Arch face voussoir', poly, y0, y1, 'front', stone)
    # Infill exactly follows the polygonal outer arc so it cannot occlude it.
    arc = sorted((outer * math.cos(math.pi*i/segments), spring + outer*math.sin(math.pi*i/segments)) for i in range(segments+1))
    # Outer crown and deck underside meet at z=4.0; no intersection.
    for i, ((x0,z0),(x1,z1)) in enumerate(zip(arc, arc[1:])):
        if z0 >= deck_bottom and z1 >= deck_bottom:
            continue
        if z0 >= deck_bottom:
            x0 = x0 + (x1-x0)*(deck_bottom-z0)/(z1-z0); z0 = deck_bottom
        elif z1 >= deck_bottom:
            x1 = x0 + (x1-x0)*(deck_bottom-z0)/(z1-z0); z1 = deck_bottom
        # triangular boundary segments avoid a zero-area prism cap.
        poly = [(x0,z0),(x1,z1),(x1,deck_bottom),(x0,deck_bottom)]
        clean = []
        for p in poly:
            if not clean or math.dist(p,clean[-1]) > 1e-7: clean.append(p)
        if len(clean)>2 and math.dist(clean[0],clean[-1]) < 1e-7: clean.pop()
        if len(clean) >= 3:
            prism('Spandrel infill', clean, -half_width, half_width, 'front', masonry)
    cube('Deck', (0,0,4.12), (9.4,4.8,.24), masonry)
    for side in (-1,1):
        cube('Parapet', (0,side*2.16,4.53), (9.4,.48,.58), masonry)
        cube('Parapet coping', (0,side*2.16,4.87), (9.4,.56,.10), stone)
    # Recalculate outward normals and explicit per-face world-projected UVs.
    for obj in bpy.context.scene.objects:
        if obj.type != 'MESH': continue
        bm=bmesh.new(); bm.from_mesh(obj.data)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bmesh.ops.triangulate(bm, faces=list(bm.faces))
        bm.to_mesh(obj.data); bm.free(); obj.data.update()
        uv = obj.data.uv_layers.active or obj.data.uv_layers.new(name='UVMap')
        for face in obj.data.polygons:
            normal = (obj.matrix_world.to_3x3() @ face.normal).normalized()
            axis = max(range(3), key=lambda j: abs(normal[j]))
            axes = [j for j in range(3) if j != axis]
            for loop in face.loop_indices:
                pos = obj.matrix_world @ obj.data.vertices[obj.data.loops[loop].vertex_index].co
                uv.data[loop].uv = (pos[axes[0]] / 2, pos[axes[1]] / 2)
    if claim() != initial_token:
        raise RuntimeError('Masonry bridge ownership token changed during build')
    # Recheck every source immediately before export.
    for source in helpers.SOURCES:
        if sha(ROOT / source['path']) != source['sha256']:
            raise RuntimeError('Masonry source changed: ' + source['path'])
    destination.parent.mkdir(parents=True, exist_ok=True)
    report.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(destination), export_format='GLB', export_tangents=True)
    if claim() != initial_token:
        raise RuntimeError('Masonry bridge ownership token changed during export')
    sources = list({(s['path'],s['role']):s for s in helpers.SOURCES}.values())
    data = {'asset_id':'masonry_arch_bridge', 'raw_glb':destination.relative_to(ROOT).as_posix(),
            'raw_sha256':sha(destination), 'build_script_sha256':sha(Path(__file__)),
            'helper_sha256':sha(ROOT/'ferramentas/rural_chapel/build.py'),
            'provenance_sha256':sha(ROOT/'assets/residential_quality/PROVENANCE.json'),
            'sources':sources, 'axes':'Blender Z-up, x along deck, y through arch',
            'design':{'span_m':5.0,'spring_m':spring,'inner_crown_m':spring+radius,
                      'vault_thickness_m':outer-radius,'width_m':4.8,'deck_top_m':4.24,
                      'overall_length_m':9.4,'parapet_top_m':4.92,'vault_segments':segments},
            'limitations':'Existing worn concrete PBR used as a masonry approximation; original geometry, not civil engineering. No visual, engine or collision acceptance.'}
    report.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print('BUILD_OK', destination, data['raw_sha256'], 'REPORT', report)


if __name__ == '__main__':
    main()
