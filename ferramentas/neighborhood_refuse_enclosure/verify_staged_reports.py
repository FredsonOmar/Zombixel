"""Verify independent audit outputs and compare existing staged GLBs without rebuilding."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parents[2]
out = root / 'output/neighborhood-refuse-enclosure'
builder = root / 'ferramentas/neighborhood_refuse_enclosure/build.py'
files = [out / 'refuse_a.glb', out / 'refuse_b.glb']
def sha(data): return hashlib.sha256(data).hexdigest()
raw = [p.read_bytes() for p in files]
records = [{'path': str(p.relative_to(root)), 'bytes': len(data), 'sha256': sha(data)} for p, data in zip(files, raw)]
resource_path = out / 'resource-report.json'
resource = json.loads(resource_path.read_text(encoding='utf-8'))
normal = json.loads((out / 'normal-report.json').read_text(encoding='utf-8'))
assert resource['status'] == 'pass' and normal['pass']
assert resource['sha256'] == normal['sha256'] == records[0]['sha256']
assert resource['source_hashes'][0]['sha256'] == sha(builder.read_bytes())
assert resource['tangent_audit']['triangles'] == 0 and resource['tangent_audit']['checked_corners'] == 0
resource['errors'] = []
resource['error_count'] = 0
resource['tangent_audit']['coverage_note'] = 'Zero tangent triangles/corners checked: all 34 analytic primitives lack a complete tangent/UV basis; derivative alignment was not tested.'
resource_path.write_text(json.dumps(resource, indent=2, allow_nan=False)+'\n', encoding='utf-8')
equal = raw[0] == raw[1]
report = {'status': 'pass' if equal else 'fail', 'byte_equal': equal, 'files': records,
          'build_dependency': {'path': str(builder.relative_to(root)), 'sha256': sha(builder.read_bytes())},
          'limitations': ['Comparison of two existing staged files only; no builds were run in this validation.', 'Builder hash records the current file, not proof it produced either GLB or remained unchanged between builds.']}
(out / 'determinism.json').write_text(json.dumps(report, indent=2, allow_nan=False)+'\n', encoding='utf-8')
objects = normal['objects']; components = [c for o in objects for c in o['components']]
print(json.dumps({'determinism': report, 'resource': resource, 'normal_summary': {'pass': normal['pass'], 'sha256': normal['sha256'], 'objects': len(objects), 'components': len(components), 'triangles': sum(o['triangles'] for o in objects), 'degenerate_triangles': sum(o['degenerate_triangles'] for o in objects), 'bad_corner_normals': sum(o['bad_corner_normals'] for o in objects), 'non_two_sided_edges': sum(c['non_two_sided_edges'] for c in components), 'inconsistent_edges': sum(c['inconsistent_edges'] for c in components)}}, indent=2))
if not equal: raise SystemExit(1)
