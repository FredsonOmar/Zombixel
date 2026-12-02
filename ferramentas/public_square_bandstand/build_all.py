"""Two fresh Mixar builds, raw tangent control, guarded repair and audit; no renders."""
import hashlib, json, os, struct, subprocess, sys
from pathlib import Path
import audit_export as api

ROOT, MODEL = api.ROOT, api.MODEL
HERE = Path(__file__).resolve().parent
validator = api.shared.load('bandstand_validator', ROOT/'ferramentas/fuel_station/validate.py')
tangent = api.shared.load('bandstand_basis', ROOT/'ferramentas/structure_completion_batch/tangent_check.py')

def sha(data): return hashlib.sha256(data).hexdigest()

def correct(path):
    original = path.read_bytes()
    a = validator.Audit(path); resource = a.run()
    if resource['errors'] or resource['warnings']: raise RuntimeError(resource)
    before = tangent.audit_tangent_basis(a)
    if before['passed']: return {'action':'none', 'before':before, 'after':before}
    if not (before['checked_corners'] > 0 and before['bad_corners'] == before['checked_corners'] and before['uv_degenerate_triangles'] == 0 and not before['attribute_errors'] and before['min_tangent_alignment'] > .98 and before['min_signed_bitangent_alignment'] < 0):
        raise RuntimeError(('unexpected tangent defect', before))
    control = MODEL.parent / ('raw-control-' + sha(original) + '.bin')
    if control.exists():
        if control.read_bytes() != original: raise RuntimeError('raw control mismatch')
    else:
        with control.open('xb') as f: f.write(original)
    raw=bytearray(original); jlen=struct.unpack_from('<I',raw,12)[0]; startbin=28+jlen
    ids={p['attributes']['TANGENT'] for m in a.doc['meshes'] for p in m['primitives']}
    for i in ids:
        ac=a.doc['accessors'][i]; view=a.doc['bufferViews'][ac['bufferView']]
        if ac['componentType']!=5126 or ac['type']!='VEC4' or view['buffer']!=0 or 'sparse' in ac: raise RuntimeError('unsupported tangent accessor')
        start=startbin+view.get('byteOffset',0)+ac.get('byteOffset',0); stride=view.get('byteStride',16)
        for n in range(ac['count']):
            off=start+n*stride+12; w=struct.unpack_from('<f',raw,off)[0]
            if abs(w)!=1: raise RuntimeError('invalid tangent W')
            struct.pack_into('<f',raw,off,-w)
    candidate=MODEL.parent/'tangent-candidate.glb'; candidate.write_bytes(raw)
    b=validator.Audit(candidate); result=b.run(); after=tangent.audit_tangent_basis(b)
    if result['errors'] or result['warnings'] or not after['passed']: raise RuntimeError((result,after))
    os.replace(candidate,path)
    return {'action':'flip_proven_inverted_w','raw_control':control.name,'raw_sha256':sha(original),'before':before,'after':after}

def main():
    claim=json.loads((HERE/'ownership.json').read_text(encoding='utf8'))
    if claim.get('token')!='3bc4ea987a1a44deae94238a6fcf104e' or claim.get('asset_id')!='public_square_bandstand': raise RuntimeError('ownership mismatch')
    exe=Path(os.environ.get('MIXAR_EXE','C:/Program Files/Mixar/mixar.exe'))
    if not exe.is_file(): raise FileNotFoundError(exe)
    results=[]
    for i in range(2):
        p=subprocess.run([str(exe),'-b','--factory-startup','-t','4','--python-exit-code','5','--python',str(HERE/'build.py')],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf8',errors='replace')
        if p.returncode: raise RuntimeError(p.stdout[-5000:])
        repair=correct(MODEL); digest=sha(MODEL.read_bytes())
        second=correct(MODEL)
        if second['action']!='none' or sha(MODEL.read_bytes())!=digest: raise RuntimeError('correction not idempotent')
        meta=MODEL.with_suffix('.asset.json'); data=json.loads(meta.read_text(encoding='utf8')); data['sha256']=digest; data['tangent_correction']=repair['action']; meta.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        report=api.audit(MODEL)
        if not report['passed']: raise RuntimeError(report)
        results.append({'build':i+1,'sha256':digest,'repair':repair,'idempotent':True})
    if results[0]['sha256']!=results[1]['sha256']: raise RuntimeError(('non-deterministic builds',results))
    p=subprocess.run([sys.executable,'-B',str(HERE/'test_geometry.py')],cwd=str(ROOT))
    if p.returncode: raise RuntimeError('geometry tests failed')
    summary={'identical':True,'results':results,'audit':report,'rendered':False}
    (MODEL.parent/'build-audit.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print('SUCCESS',json.dumps({'sha256':results[0]['sha256'],'raw_sha256':results[0]['repair'].get('raw_sha256'),'builds':2,'idempotent':True}))

if __name__=='__main__': main()
