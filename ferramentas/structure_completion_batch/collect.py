"""Reconcile the exact batch manifest against real exported group artifacts.
Run after all producer groups finish. Missing work is an error, never a pass.
"""
from pathlib import Path
import hashlib
import importlib.util
import json
from PIL import Image
from tangent_check import audit_tangent_basis

ROOT=Path(__file__).resolve().parents[2]
TOOL=Path(__file__).resolve().parent
OUT=ROOT/'output/structure-completion-batch'
ASSETS=ROOT/'assets/environment_3d/structure_completion_batch'
spec=importlib.util.spec_from_file_location('completion_batch_glb_audit',ROOT/'ferramentas/fuel_station/validate.py')
audit_module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit_module)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def collect():
    manifest=json.loads((TOOL/'manifest.json').read_text(encoding='utf-8'))
    owner=json.loads((TOOL/'ownership.json').read_text(encoding='utf-8'))
    if owner['owner']!=manifest['owner']:
        raise ValueError('Batch ownership changed')
    expected={(item['id'],state):(item['group'],item['label']) for item in manifest['items'] for state in item['states']}
    if len(expected)!=sum(len(item['states']) for item in manifest['items']):
        raise ValueError('Duplicate design/state pair in batch scope')
    found={}
    failures=[]
    reports=[]
    for group in sorted({item['group'] for item in manifest['items']}):
        path=OUT/group/'result.json'
        if not path.is_file():
            failures.append('Group result missing: '+group)
            continue
        result=json.loads(path.read_text(encoding='utf-8'))
        if result.get('status')!='technically_verified':
            failures.append('Producer group has unresolved work: '+group+' ('+str(result.get('status'))+')')
        artifacts=result.get('artifacts')
        if not isinstance(artifacts,list) or not artifacts:
            failures.append('Group artifact list empty: '+group)
            continue
        reports.append({'group':group,'path':path.relative_to(ROOT).as_posix(),'sha256':sha(path),'producer_status':result.get('status')})
        for row in artifacts:
            try:
                pair=(row['id'],row['state'])
                if pair not in expected or expected[pair][0]!=group:
                    raise ValueError('Unrequested artifact '+repr(pair))
                if pair in found:
                    raise ValueError('Duplicate delivered artifact '+repr(pair))
                model=Path(row['glb']).resolve()
                model.relative_to((ASSETS/group).resolve())
                if model.suffix.lower()!='.glb' or not model.is_file() or model.is_symlink():
                    raise ValueError('Invalid GLB path '+str(model))
                digest=sha(model)
                if digest!=row['sha256']:
                    raise ValueError('Producer GLB hash mismatch '+str(model))
                auditor=audit_module.Audit(model)
                audit=auditor.run()
                if audit['errors'] or audit['warnings']:
                    raise ValueError('GLB audit failed '+repr(audit['errors']+audit['warnings']))
                basis=audit_tangent_basis(auditor)
                if not basis['passed']:
                    raise ValueError('Exported UV/tangent basis failed '+repr(basis))
                stats=audit['statistics']
                if row['meshes']!=stats['meshes'] or row['triangles']!=stats['triangles']:
                    raise ValueError('Producer count mismatch '+repr(pair))
                renders=[]
                for frame in row['renders']:
                    if frame.get('model_sha256')!=digest:
                        raise ValueError('Render record is not bound to this GLB revision: '+repr(pair))
                    p=Path(frame['path']).resolve()
                    p.relative_to((OUT/group).resolve())
                    if sha(p)!=frame['sha256']:
                        raise ValueError('Render hash mismatch '+str(p))
                    with Image.open(p) as im:
                        im.load()
                        if min(im.size)<128:
                            raise ValueError('Render is too small '+str(p))
                        size=list(im.size)
                    renders.append({'path':p.relative_to(ROOT).as_posix(),'sha256':frame['sha256'],'dimensions':size})
                if not renders:
                    raise ValueError('No actual inspection render '+repr(pair))
                slug=pair[0]+'--'+pair[1]
                found[pair]={'id':pair[0],'state':pair[1],'slug':slug,'group':group,'label':expected[pair][1]+' — '+pair[1],'path':model.relative_to(ROOT).as_posix(),'sha256':digest,'bytes':model.stat().st_size,'meshes':stats['meshes'],'triangles':stats['triangles'],'images':stats['images'],'tangent_basis':basis,'renders':renders}
            except (KeyError,TypeError,ValueError,OSError) as exc:
                failures.append(group+': '+str(exc))
    missing=sorted(set(expected)-set(found))
    if missing:
        failures.append('Missing design/state pairs: '+repr(missing))
    delivered=[found[pair] for pair in expected if pair in found]
    report={'scope_manifest_sha256':sha(TOOL/'manifest.json'),'owner':owner['owner'],'expected_designs':len(manifest['items']),'expected_state_files':len(expected),'delivered_designs':len({r['id'] for r in delivered}),'delivered_state_files':len(delivered),'groups':reports,'artifacts':delivered,'errors':failures,'status':'verified_resource_inventory' if not failures else 'incomplete_or_failed','limits':['No human aesthetic acceptance','Resource checks are not Godot/gameplay acceptance','Viewer lifecycle and pixel review are separate gates']}
    OUT.mkdir(parents=True,exist_ok=True)
    target=OUT/('verified-inventory.json' if not failures else 'incomplete-inventory.json')
    target.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k not in ['artifacts','groups']},ensure_ascii=False,indent=2))
    return 0 if not failures else 1


if __name__=='__main__':
    raise SystemExit(collect())
