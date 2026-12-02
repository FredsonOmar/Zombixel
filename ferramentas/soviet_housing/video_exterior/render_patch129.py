"""129 reimports the actual new sample with127's frozen presentation unchanged."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment129'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    claim=json.loads((OUT/'claim.json').read_text())
    helper=Path(__file__).with_name('render_patch127.py')
    assert sha(helper)==claim['frozen_inputs'][str(helper)]
    old=helper.read_text();source=old
    changes=[("review-65/environment127'","review-65/environment129'"),
             ("case=os.environ.get('PATCH127_CASE','control125');assert case in ('control125','candidate127')","case='candidate129'"),
             ("m=json.loads((OUT/'samples/manifest.json').read_text());row=next(x for x in m['samples'] if x['case']==case)","row=json.loads((OUT/'sample/manifest.json').read_text())"),
             ("assert sha(c['baseline_model'])==c['baseline_model_sha256']","assert sha(c['source_model'])==c['frozen_inputs'][c['source_model']]"),
             ("c['STOP_sha256']","c['frozen_inputs']['C:/Projects/regression-automation/state/STOP']")]
    for a,b in changes:
        assert source.count(a)==1,a
        source=source.replace(a,b,1)
    reversed_source=source
    for a,b in reversed(changes):reversed_source=reversed_source.replace(b,a,1)
    assert reversed_source==old
    ns={'__file__':__file__,'__name__':'patch129_capture'}
    exec(compile(source,str(helper),'exec'),ns);ns['main']()
    folder=OUT/'capture-candidate129';expanded=folder/'expanded-render.py'
    with expanded.open('x',encoding='utf-8') as f:f.write(source)
    provenance={'helper':str(helper),'helper_sha256':sha(helper),'expanded':str(expanded),
                'expanded_sha256':sha(expanded),'only_io_rebound':True,'camera_light_material_settings_unchanged':True}
    with (folder/'adapter-provenance.json').open('x',encoding='utf-8') as f:json.dump(provenance,f,indent=2)


if __name__=='__main__':main()
