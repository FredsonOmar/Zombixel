"""Apply only a fully measured, hash-bound, uniform tangent-W correction."""
import hashlib
import importlib.util
import json
import math
import struct
from pathlib import Path

R = Path(__file__).resolve().parents[2]
T = Path(__file__).resolve().parent
O = (R / 'output/street-double-parking-meter').resolve()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def correct_bytes(raw, report):
    if report.get('sha256') != sha(raw) or report.get('errors') != []:
        raise ValueError('unmatched or erroneous raw audit')
    if report.get('status') == 'PASS' and report.get('warnings') == []:
        return raw, 'already_correct'
    if report.get('status') != 'WARN':
        raise ValueError('raw audit is not a correctable warning')
    b = bytearray(raw)
    if len(b) < 28 or struct.unpack_from('<4sII', b) != (b'glTF', 2, len(b)):
        raise ValueError('invalid GLB header')
    n, kind = struct.unpack_from('<I4s', b, 12)
    if kind != b'JSON' or 28 + n > len(b):
        raise ValueError('invalid GLB JSON chunk')
    doc = json.loads(b[20:20+n])
    binary_len, kind = struct.unpack_from('<I4s', b, 20+n)
    base = 28+n
    if kind != b'BIN\0' or base + binary_len > len(b):
        raise ValueError('invalid binary chunk')
    expected = {(mi, pi) for mi, mesh in enumerate(doc['meshes']) for pi, _ in enumerate(mesh['primitives'])}
    items = report['primitives']
    actual = [(it['mesh'], it['primitive']) for it in items]
    if not expected or len(actual) != len(expected) or set(actual) != expected:
        raise ValueError('incomplete or duplicate primitive audit')
    expected_warnings = {f'mesh {mi} primitive {pi}: tangent/UV basis discrepancies; see tangent_basis' for mi, pi in expected}
    if len(report['warnings']) != len(expected_warnings) or set(report['warnings']) != expected_warnings:
        raise ValueError('unrelated or missing audit warnings')
    seen = set()
    for it in items:
        t = it['tangent_basis']
        samples = t['vertex_triangle_samples']
        if t.get('status') != 'checked' or not samples or t['handedness_mismatch_samples'] != samples or any(t[k] for k in ('opposite_tangent_direction_samples', 'uv_degenerate_triangles', 'geometric_degenerate_triangles_skipped', 'normal_tangent_nonorthogonal_vertices_over_0_02')):
            raise ValueError('mixed or invalid tangent basis')
        idx = doc['meshes'][it['mesh']]['primitives'][it['primitive']]['attributes']['TANGENT']
        if idx in seen:
            continue
        seen.add(idx)
        a = doc['accessors'][idx]
        v = doc['bufferViews'][a['bufferView']]
        if a['componentType'] != 5126 or a['type'] != 'VEC4' or v.get('buffer', 0) != 0 or 'sparse' in a:
            raise ValueError('unsupported tangent accessor')
        stride = v.get('byteStride', 16)
        offset = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        count = a['count']
        if stride < 16 or count <= 0 or offset < v.get('byteOffset', 0) or offset + (count-1)*stride + 16 > v.get('byteOffset', 0) + v['byteLength'] or offset + (count-1)*stride + 16 > binary_len:
            raise ValueError('tangent accessor out of bounds')
        for i in range(count):
            at = base + offset + i*stride + 12
            w = struct.unpack_from('<f', b, at)[0]
            if not math.isfinite(w) or abs(abs(w)-1) > 1e-6:
                raise ValueError('invalid tangent W')
            struct.pack_into('<f', b, at, -w)
    return bytes(b), 'corrected'


def main():
    import argparse
    parser = argparse.ArgumentParser(description='Proof-gated correction of a staged double parking meter candidate')
    parser.add_argument('raw', type=Path)
    parser.add_argument('--proof', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    raw_path, proof, output = (p.resolve() for p in (args.raw, args.proof, args.output))
    if any(not p.is_relative_to(O) or p == O for p in (raw_path, proof, output)):
        raise ValueError('all paths must be within double parking meter staging')
    if output in (raw_path, proof) or output.exists():
        raise ValueError('output must be a new file, distinct from inputs')
    spec = importlib.util.spec_from_file_location('planter_build', T/'build.py')
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    token = build.claim()
    raw = raw_path.read_bytes()
    report = json.loads(proof.read_text(encoding='utf8'))
    corrected, status = correct_bytes(raw, report)
    if build.claim() != token:
        raise RuntimeError('ownership changed')
    with output.open('xb') as f:
        f.write(corrected)
    print(status, sha(corrected))


if __name__ == '__main__':
    main()
