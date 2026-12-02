"""Guarded correction of a measured uniform tangent-W export defect."""
import hashlib
import importlib.util
import json
from pathlib import Path
import struct

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('road_basis_audit',HERE/'audit.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


def correct(path,report_path):
    path=Path(path);raw=path.read_bytes();before=module.RoadAudit(path).run()
    assert not before['errors'],before['errors']
    basis=[p['tangent_basis'] for p in before['primitives']]
    assert basis and all(b['status']=='checked' and b['vertex_triangle_samples']>0 and b['uv_degenerate_triangles']==0 and b['opposite_tangent_direction_samples']==0 and b['normal_tangent_nonorthogonal_vertices_over_0_02']==0 for b in basis)
    mismatches=[b['handedness_mismatch_samples'] for b in basis]
    if not any(mismatches):return {'status':'already_correct','sha256':hashlib.sha256(raw).hexdigest()}
    assert all(b['handedness_mismatch_samples']==b['vertex_triangle_samples'] for b in basis),'Mixed tangent defects require individual investigation'
    doc=module.RoadAudit(path);doc.read();data=bytearray(raw)
    size=struct.unpack_from('<I',raw,12)[0];bin_start=20+size+8
    accessors={p['attributes']['TANGENT'] for m in doc.doc['meshes'] for p in m['primitives']}
    changed=set()
    for idx in accessors:
        a=doc.doc['accessors'][idx];v=doc.doc['bufferViews'][a['bufferView']]
        assert a['type']=='VEC4' and a['componentType']==5126 and 'sparse' not in a
        stride=v.get('byteStride',16);start=bin_start+v.get('byteOffset',0)+a.get('byteOffset',0)
        for i in range(a['count']):
            offset=start+i*stride+12;w=struct.unpack_from('<f',data,offset)[0];assert w in (-1,1)
            struct.pack_into('<f',data,offset,-w);changed.update(range(offset,offset+4))
    assert all(a==b or i in changed for i,(a,b) in enumerate(zip(raw,data)))
    candidate=path.with_suffix('.tangent-check.glb');candidate.write_bytes(data)
    try:
        after=module.RoadAudit(candidate).run();assert not after['errors'] and not after['warnings'],(after['errors'],after['warnings'])
        path.write_bytes(data)
    finally:candidate.unlink(missing_ok=True)
    report={'status':'PASS','before_sha256':hashlib.sha256(raw).hexdigest(),'after_sha256':hashlib.sha256(data).hexdigest(),'uniform_wrong_handedness_samples':sum(mismatches),'accessors_corrected':len(accessors),'only_tangent_w_bytes_changed':True,'after_errors':after['errors'],'after_warnings':after['warnings']}
    Path(report_path).write_text(json.dumps(report,indent=2),encoding='utf-8')
    return report


if __name__=='__main__':
    root=HERE.parents[1]
    print(correct(root/'assets/environment_3d/roadside_return_point/ponto_retorno.glb',root/'output/roadside-return-point/tangent-correction.json'))
