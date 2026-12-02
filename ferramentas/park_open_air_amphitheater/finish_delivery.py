"""Read back exact published open-air amphitheater and bind final browser pixels to that resource."""
from pathlib import Path
import json
import acceptance as a
import parent_finalize as final

def store(p,data):
    if p.exists():assert final.read(p)==data
    else:
        with p.open('x',encoding='utf8') as f:json.dump(data,f,indent=2,ensure_ascii=False,allow_nan=False,default=a.encode)
def main():
    claim=a.guard();model=a.ROOT/claim['model'];candidate=final.BUILDOUT/'amphitheater_a.glb';meta=final.read(model.with_suffix('.asset.json'));completion=final.read(a.OUT/'parent-completion.json');h=a.sha(model)
    assert model.read_bytes()==candidate.read_bytes() and h==meta['sha256']==completion['sha256']
    assert completion['acceptance_dependencies']==a.dependencies()
    g=a.evaluate(model,final.read(a.SOURCE/'specification.json'));assert g['passed'] is True and g['sha256']==h
    assert g['meshes']==meta['meshes']==25 and g['triangles']==meta['triangles']==300
    assert meta['sources']==[] and meta['human_appearance_approved'] is False and meta['engine_integration'] is False
    store(a.OUT/'canonical-readback.json',dict(passed=True,model=claim['model'],sha256=h,bytes=model.stat().st_size,geometry=g))
    browser=final.read(a.OUT/'browser-validation.json');assert browser['model']=='park-open-air-amphitheater' and browser['meshes']==25
    assert browser['orbit'] and browser['zoom'] and not browser['render_errors'] and browser['unchanged_model']['sha256']==h
    assert [r['mode'] for r in browser['results']]==['close','crash','unchanged-reopen']
    for r in browser['results']:assert r['sha256']==h and r['launcher_exit']==0 and all(r[k] is True for k in ('listener_closed','supervisor_closed','browser_closed'))
    visual=dict(source_sha256=h,reviewer_role='parent_independent_pixel_review',technical_preview_inspected=True,human_appearance_approved=False,images={name:a.sha(a.OUT/('browser-'+name+'.png')) for name in ('hero','front','reverse','top')},adapter_sha256=a.sha(a.SOURCE/'review.py'),browser_report_sha256=a.sha(a.OUT/'browser-validation.json'),observations=['Quatro vistas browser completas sem recorte ou estrias periódicas evidentes; sombra no chão e self-shadow mantidas.','Três níveis semicirculares e palco separados legíveis; vista frontal baixa comprime alturas e verso esconde parte dos terraços naturalmente.','Terraços facetados e superfícies uniformes sem juntas/desgaste/microtextura; contraste material discreto sob luz clara, sem ocupação pública ou acústica certificada.'])
    store(a.OUT/'parent-browser-visual.json',visual)
    result=dict(passed=True,model=claim['model'],sha256=h,meshes=meta['meshes'],triangles=meta['triangles'],bytes=meta['bytes'],dimensions_source_xyz_m=[b-a0 for a0,b in zip(*completion['bounds_z_up'])],interfaces=completion['interfaces'],distinct_pairs=completion['distinct_pairs'],interface_mutations=completion['interface_mutations'],contributing_triangle_removals=completion['contributing_triangle_removals'],baseline_files=completion['baseline_files'],baseline_unchanged=completion['baseline_unchanged'],observed_differences=completion['observed_differences'],shape_mutations=completion['shape_mutations'],profile_sample_count=completion['profile_sample_count'],entry_html_bytes=(a.OUT/'review.html').stat().st_size,reused_renderer_bytes=(a.ROOT/'ferramentas/catalog_ui/viewer.js').stat().st_size,reused_vendor_bytes=(a.ROOT/'ferramentas/catalog_ui/vendor.js').stat().st_size,launcher='Abrir modelo Anfiteatro aberto.vbs',viewer_acceptance=dict(orbit=True,zoom=True,normal_close=True,crash_cleanup=True,unchanged_reopen=True,self_shadow=True,render_errors=[]),canonical_readback_sha256=a.sha(a.OUT/'canonical-readback.json'),browser_visual_sha256=a.sha(a.OUT/'parent-browser-visual.json'),human_appearance_approved=False,engine_integration=False,main_catalog_pending=True,central_stop_preserved=Path('C:/Projects/regression-automation/state/STOP').exists(),limitations=completion['limitations'])
    assert a.guard()==claim
    store(a.OUT/'parent-delivery.json',result)
    print(json.dumps({k:result[k] for k in ('passed','model','sha256','meshes','triangles','bytes','dimensions_source_xyz_m','interfaces','distinct_pairs','interface_mutations','contributing_triangle_removals','baseline_files','baseline_unchanged','entry_html_bytes','shape_mutations')},indent=2))
if __name__=='__main__':main()
