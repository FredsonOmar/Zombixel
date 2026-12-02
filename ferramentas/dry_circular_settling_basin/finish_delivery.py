"""Read back the exact published basin and bind independent browser pixel review."""
from pathlib import Path
import json
import acceptance as a
import cavity_checks as cavity
import parent_finalize as final


def store(path, data):
    if path.exists():
        assert json.loads(path.read_text(encoding='utf8')) == data
    else:
        with path.open('x', encoding='utf8') as stream:
            json.dump(data, stream, indent=2, ensure_ascii=False, allow_nan=False, default=a.encode)


def main():
    claim = a.guard()
    model = a.ROOT/claim['model']
    candidate = final.BUILDOUT/'basin_a.glb'
    metadata = final.read(model.with_suffix('.asset.json'))
    completion = final.read(a.OUT/'parent-completion.json')
    digest = a.sha(model)
    assert digest == a.sha(candidate) == metadata['sha256'] == completion['sha256']
    assert model.read_bytes() == candidate.read_bytes()
    assert completion['acceptance_dependencies'] == a.dependencies()
    spec = final.read(a.SOURCE/'specification.json')
    geometry = a.evaluate(model, spec)
    interior = cavity.evaluate(model, spec)
    assert geometry['passed'] is True and interior['passed'] is True
    assert metadata['meshes'] == geometry['meshes'] == 19 and metadata['triangles'] == geometry['triangles'] == 276
    assert metadata['sources'] == [] and metadata['human_appearance_approved'] is False and metadata['engine_integration'] is False
    store(a.OUT/'canonical-readback.json', dict(passed=True, model=claim['model'], sha256=digest, bytes=model.stat().st_size, geometry=geometry, interior=interior))
    browser = final.read(a.OUT/'browser-validation.json')
    assert browser['model'] == 'dry-circular-settling-basin' and browser['meshes'] == metadata['meshes']
    assert browser['orbit'] and browser['zoom'] and not browser['render_errors']
    assert browser['unchanged_model']['sha256'] == digest
    assert [r['mode'] for r in browser['results']] == ['close', 'crash', 'unchanged-reopen']
    for row in browser['results']:
        assert row['sha256'] == digest and row['launcher_exit'] == 0
        assert all(row[k] is True for k in ('listener_closed', 'supervisor_closed', 'browser_closed'))
    images = {name: a.sha(a.OUT/('browser-'+name+'.png')) for name in ('hero', 'front', 'reverse', 'top')}
    visual = dict(source_sha256=digest, reviewer_role='parent_independent_pixel_review', technical_preview_inspected=True, human_appearance_approved=False, images=images, adapter_sha256=a.sha(a.SOURCE/'review.py'), browser_report_sha256=a.sha(a.OUT/'browser-validation.json'), observations=['Quatro vistas browser completas e legíveis; interior e poste expostos nas oblíquas/elevada, frontal baixa oculta naturalmente o piso.','Self-shadow e sombra no chão mantidas; nenhuma faixa periódica ou recorte evidente nas quatro capturas finais.','Materiais uniformes e geometria facetada simplificada; acabamento não aprovado esteticamente pelo usuário.'])
    store(a.OUT/'parent-browser-visual.json', visual)
    result = dict(passed=True, model=claim['model'], sha256=digest, meshes=metadata['meshes'], triangles=metadata['triangles'], bytes=metadata['bytes'], dimensions_source_xyz_m=[b-a0 for a0,b in zip(*completion['bounds_z_up'])], interfaces=completion['interfaces'], distinct_pairs=completion['distinct_pairs'], interface_mutations=completion['interface_mutations'], contributing_triangle_removals=completion['contributing_triangle_removals'], cavity_rays=completion['cavity_rays'], cavity_negative_controls=completion['cavity_negative_controls'], opening_subvolumes=completion['opening_subvolumes'], baseline_files=completion['baseline_files'], baseline_unchanged=completion['baseline_unchanged'], observed_differences=completion['observed_differences'], entry_html_bytes=(a.OUT/'review.html').stat().st_size, reused_renderer_bytes=(a.ROOT/'ferramentas/catalog_ui/viewer.js').stat().st_size, reused_vendor_bytes=(a.ROOT/'ferramentas/catalog_ui/vendor.js').stat().st_size, launcher='Abrir modelo Bacia de decantacao seca.vbs', viewer_acceptance=dict(orbit=True,zoom=True,normal_close=True,crash_cleanup=True,unchanged_reopen=True,self_shadow=True,render_errors=[]), canonical_readback_sha256=a.sha(a.OUT/'canonical-readback.json'), browser_visual_sha256=a.sha(a.OUT/'parent-browser-visual.json'), human_appearance_approved=False, engine_integration=False, main_catalog_pending=True, central_stop_preserved=Path('C:/Projects/regression-automation/state/STOP').exists(), limitations=completion['limitations'])
    assert a.guard() == claim
    store(a.OUT/'parent-delivery.json', result)
    print(json.dumps({k:result[k] for k in ('passed','model','sha256','meshes','triangles','bytes','dimensions_source_xyz_m','interfaces','distinct_pairs','interface_mutations','contributing_triangle_removals','baseline_files','baseline_unchanged','entry_html_bytes')}, indent=2))


if __name__ == '__main__':
    main()
