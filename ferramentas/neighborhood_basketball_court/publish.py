"""Publish the existing audited/rendered court; never rebuild canonical bytes."""
from pathlib import Path
import hashlib,importlib.util,json,os
from PIL import Image

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/neighborhood-basketball-court'
MODEL=ROOT/'assets/environment_3d/neighborhood_basketball_court/quadra_basquete.glb'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    claim=json.loads((HERE/'ownership.json').read_text(encoding='utf-8'))
    assert claim['asset_id']=='neighborhood_basketball_court' and claim['owner']=='hospital-corridors-doors-roadside-sequence' and claim['status'] in ('reserved','delivered')
    candidate=OUT/'run4/court-corrected.glb';h=sha(candidate)
    assert sha(OUT/'run3/court-corrected.glb')==h
    assert sha(OUT/'run3/court.glb')==sha(OUT/'run4/court.glb')
    source=json.loads((OUT/'run4/source-record.json').read_text())
    assert sha(HERE/'build.py')==source['builder_sha256'] and sha(OUT/'court_albedo.png')==source['authored_albedo_sha256']
    for row in source['sources']:assert sha(ROOT/row['path'])==row['sha256']
    spec=importlib.util.spec_from_file_location('court_publication_audit',ROOT/'ferramentas/roadside_return_point/audit.py')
    auditor=importlib.util.module_from_spec(spec);spec.loader.exec_module(auditor)
    audit=auditor.RoadAudit(candidate).run();assert audit['status']=='PASS' and not audit['errors'] and not audit['warnings']
    geometry=json.loads((OUT/'geometric-staging-report.json').read_text())
    assert geometry['passed'] and geometry['model_sha256']==h and len(geometry['checks'])>0 and all(r['passed'] for r in geometry['checks'])
    images=json.loads((OUT/'render-manifest.json').read_text())
    assert images['model_sha256']==h and images['script_sha256']==sha(HERE/'render.py')
    assert len(images['images'])==4 and {r['view'] for r in images['images']}=={'overview','opposite','elevated','hoop-closeup'}
    for row in images['images']:
        path=Path(row['path']);assert sha(path)==row['sha256']
        with Image.open(path) as image:image.load()
    evidence=json.loads((OUT/'independent-evidence.json').read_text())
    assert evidence['sha256']==h and evidence['reproducibility_existing_runs']['same_final'] and evidence['repair_diff']['only_tangent_w_bytes']
    for k in ('position_degenerate','uv_degenerate','index_errors','normal_nonunit','tangent_nonunit','normal_tangent_nonorthogonal','handedness_mismatch','opposite_tangent','invalid_w'):
        assert evidence['statistics'][k]==0,(k,evidence['statistics'][k])
    meta={'asset_id':claim['asset_id'],'label':'Quadra de basquete de bairro','sha256':h,'meshes':len(audit['doc']['meshes']) if 'doc' in audit else evidence['container']['meshes'],
          'triangles':evidence['statistics']['triangles'],'embedded_images':len(audit['images']),'size_bytes':candidate.stat().st_size,
          'dimensions_y_up_m':audit['geometry_evidence']['bounds']['extent'],'sources':source['sources'],
          'authored_texture':{'path':'output/neighborhood-basketball-court/court_albedo.png','sha256':source['authored_albedo_sha256'],'method':'original script-drawn albedo including markings; no coplanar line meshes'},
          'method':'Original local script-authored Mixar/bpy geometry; reused verified PBR normal/roughness, analytic metal and authored painted albedo',
          'source_recipe':'ferramentas/neighborhood_basketball_court/build.py plus finish.py (staging only)',
          'source_builder_sha256':source['builder_sha256'],'scope':'One static environmental design; artistic dimensions not sports homologation; no nets, ball, people, gameplay, collision, LOD or Godot acceptance',
          'aesthetic_approval':'pending','net':'omitted','render_manifest':'output/neighborhood-basketball-court/render-manifest.json'}
    if MODEL.exists():assert sha(MODEL)==h,'Refuse overwriting a different canonical model'
    else:
        MODEL.parent.mkdir(parents=True,exist_ok=True);temp=MODEL.with_suffix('.candidate.glb');temp.write_bytes(candidate.read_bytes());assert sha(temp)==h;os.replace(temp,MODEL)
    metadata=MODEL.with_suffix('.asset.json');temp=metadata.with_suffix('.candidate.json')
    temp.write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');os.replace(temp,metadata)
    assert sha(MODEL)==json.loads(metadata.read_text(encoding='utf-8'))['sha256']==h
    result={'status':'PASS','model':MODEL.as_posix(),'sha256':h,'meshes':meta['meshes'],'triangles':meta['triangles'],'dimensions_y_up_m':meta['dimensions_y_up_m'],'geometry_checks':len(geometry['checks']),'render_views':4,'sources_verified':True,'note':'Canonical model and metadata individually replaced; not a crash-recoverable pair transaction'}
    (OUT/'publication.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
