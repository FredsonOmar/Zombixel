"""Reproduce the corrected bridge into staging, then exercise strict checks."""
from pathlib import Path
import hashlib,json,subprocess,sys,struct
import geometry_common as common
ROOT=common.ROOT;HERE=Path(__file__).resolve().parent;OUT=ROOT/'output/masonry-arch-bridge';STAGE=OUT/'staging'
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
read=lambda path:json.loads(path.read_text(encoding='utf8'))

def guard():
    c=read(HERE/'ownership.json');p=read(HERE/'production.json')
    assert c['asset_id']==p['asset_id']=='masonry_arch_bridge' and c['owner']==p['owner']=='fuel-market-urban-industrial-follow-on'
    assert c['status'] in ('reserved','visual_resource_delivered_human_engine_integration_pending') and c['token']
    return c['token']

def repair(source,target):
    parser=common.load('arch_bridge_repair_parser',ROOT/'ferramentas/fuel_station/validate.py')
    tangents=common.load('arch_bridge_repair_tangents',ROOT/'ferramentas/structure_completion_batch/tangent_check.py')
    raw=source.read_bytes();audit=parser.Audit(source);resource=audit.run();before=tangents.audit_tangent_basis(audit)
    assert not resource['errors'] and not resource['warnings'],resource
    result=bytearray(raw);changed=False
    if not before['passed']:
        assert before['checked_corners'] and before['bad_corners']==before['checked_corners'] and before['uv_degenerate_triangles']==0 and not before['attribute_errors'] and before['min_tangent_alignment']>.98 and before['min_signed_bitangent_alignment']<0,before
        base=28+struct.unpack_from('<I',result,12)[0]
        for index in {primitive['attributes']['TANGENT'] for mesh in audit.doc['meshes'] for primitive in mesh['primitives']}:
            accessor=audit.doc['accessors'][index];view=audit.doc['bufferViews'][accessor['bufferView']]
            assert accessor['componentType']==5126 and accessor['type']=='VEC4' and view['buffer']==0 and 'sparse' not in accessor
            for i in range(accessor['count']):
                offset=base+view.get('byteOffset',0)+accessor.get('byteOffset',0)+i*view.get('byteStride',16)+12
                value=struct.unpack_from('<f',result,offset)[0];assert abs(value)==1;struct.pack_into('<f',result,offset,-value)
        changed=True
    target.write_bytes(result);final=parser.Audit(target);report=final.run();after=tangents.audit_tangent_basis(final)
    assert not report['errors'] and not report['warnings'] and after['passed']
    target.with_suffix('.repair.json').write_text(json.dumps({'raw_sha256':hashlib.sha256(raw).hexdigest(),'sha256':sha(target),'repaired_uniform_w':changed,'before':before,'after':after},indent=2)+'\n',encoding='utf8')
    return report

def run(args,log):
    result=subprocess.run(args,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    log.write_bytes(result.stdout)
    if result.returncode:raise RuntimeError(str(log)+': '+result.stdout.decode('utf8',errors='replace')[-3000:])
    return result.stdout

def main():
    token=guard();STAGE.mkdir(parents=True,exist_ok=True)
    hashes=[];sources=[]
    for suffix in ('a','b'):
        raw=STAGE/('raw-'+suffix+'.glb');final=STAGE/('final-'+suffix+'.glb')
        run(['C:/Program Files/Mixar/mixar.exe','-b','--factory-startup','-t','4','--python-exit-code','5','--python',str(HERE/'build.py'),'--','--output',str(raw)],STAGE/('build-'+suffix+'.log'))
        assert guard()==token
        resource=repair(raw,final);hashes.append(sha(final));source=read(raw.with_suffix('.build.json'));sources=source['sources']
        # Applying the correction again must be a no-op, not toggle W back.
        check=STAGE/('idempotence-'+suffix+'.glb');repair(final,check);assert sha(check)==sha(final)
        for name in ('audit_export','test_geometry','test_joints'):
            output=run([sys.executable,'-B',str(HERE/(name+'.py')),str(final)],STAGE/(suffix+'-'+name+'.log'))
            proof=json.loads(output);assert proof['passed'] and proof['sha256']==sha(final)
    assert hashes[0]==hashes[1] and guard()==token
    strict=common.load('arch_bridge_metadata_bounds',ROOT/'ferramentas/neighborhood_garage_row/audit_export.py').audit(STAGE/'final-b.glb');assert strict['passed']
    dims=strict['scene_geometry']['dimensions'];stats=resource['statistics']
    for row in sources:assert sha(ROOT/row['path'])==row['sha256']
    meta={'asset_id':'masonry_arch_bridge','sha256':hashes[1],'meshes':stats['meshes'],'triangles':stats['triangles'],'sources':sources,'method':'Original local Mixar/bpy scripted geometry','materials':'Existing worn-concrete PBR as masonry approximation, not a stone scan','dimensions_m_z_up':[dims[0],dims[2],dims[1]],'scope':'One static curved open-arch bridge; artistic dimensions, no terrain, water, engineering or gameplay'}
    (STAGE/'final-b.asset.json').write_text(json.dumps(meta,indent=2)+'\n',encoding='utf8')
    dependency_paths=[HERE/'build.py',HERE/'geometry_common.py',HERE/'geometry_checks.py',HERE/'test_geometry.py',HERE/'test_joints.py',ROOT/'ferramentas/rural_chapel/build.py',ROOT/'ferramentas/bulk_material_storage_bays/test_joints.py']
    repeat={'identical':True,'sha256':hashes[1],'build_script_sha256':sha(HERE/'build.py'),'pipeline_sha256':sha(Path(__file__)),'files':['output/masonry-arch-bridge/staging/final-a.glb','output/masonry-arch-bridge/staging/final-b.glb'],'dependencies':{p.relative_to(ROOT).as_posix():sha(p) for p in dependency_paths}}
    (OUT/'repeatability.json').write_text(json.dumps(repeat,indent=2)+'\n',encoding='utf8')
    print('TWO FRESH BUILDS VERIFIED',hashes[1],stats)

if __name__=='__main__':main()
