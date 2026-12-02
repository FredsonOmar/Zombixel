"""130 presentation-only denoising diagnostic on exact129 GLB.
Same frozen127/129 camera/light/material/sampling; only denoising True->False.
"""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment130'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    claim=json.loads((OUT/'render-diagnostic-claim.json').read_text())
    for p,v in claim['frozen_inputs'].items():assert sha(p)==v,p
    helper=Path(__file__).with_name('render_patch127.py');old=helper.read_text();source=old
    changes=[("review-65/environment127'","review-65/environment130'"),
             ("case=os.environ.get('PATCH127_CASE','control125');assert case in ('control125','candidate127')","case='quality130_raw32'"),
             ("c=json.loads((OUT/'claim.json').read_text())","c=json.loads((OUT/'render-diagnostic-claim.json').read_text())"),
             ("m=json.loads((OUT/'samples/manifest.json').read_text());row=next(x for x in m['samples'] if x['case']==case)","row=json.loads(Path(%r).read_text())"%claim['sample_manifest']),
             ("scene.cycles.use_denoising=True","scene.cycles.use_denoising=False")]
    for a,b in changes:
        assert source.count(a)==1,a;source=source.replace(a,b,1)
    reverted=source
    for a,b in reversed(changes):reverted=reverted.replace(b,a,1)
    assert reverted==old
    ns={'__file__':__file__,'__name__':'quality130_raw'};exec(compile(source,str(helper),'exec'),ns);ns['main']()
    folder=OUT/'capture-quality130_raw32';expanded=folder/'expanded-render.py'
    with expanded.open('x',encoding='utf-8') as f:f.write(source)
    report={'original_helper':str(helper),'original_helper_sha256':sha(helper),'expanded':str(expanded),'expanded_sha256':sha(expanded),
            'semantic_render_change':'Only scene.cycles.use_denoising True to False; samples remain32. Other changes rebind input/output/claim identifiers.',
            'use_denoising':False,'control_use_denoising':True,'render_samples':32,'model_changed':False,
            'expected_noise_warning':'Raw32maycontainMonteCarlo noise. Increased contrast alone is not recovered geometric detail or reference fidelity.'}
    with (folder/'diagnostic.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2)


if __name__=='__main__':main()
