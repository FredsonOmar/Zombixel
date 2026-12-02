"""130 raw128 convergence control; keep exact raw32 scene, change samples only."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment130'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    c=json.loads((OUT/'convergence-claim.json').read_text())
    for p,v in c['frozen_inputs'].items():assert sha(p)==v,p
    original=Path(c['raw32_expanded']);old=original.read_text();source=old
    changes=[("case='quality130_raw32'","case='quality130_raw128'"),('scene.cycles.samples=32','scene.cycles.samples=128')]
    for a,b in changes:
        assert source.count(a)==1,a;source=source.replace(a,b,1)
    back=source
    for a,b in reversed(changes):back=back.replace(b,a,1)
    assert back==old and source.count('scene.cycles.use_denoising=False')==1
    ns={'__file__':__file__,'__name__':'quality130_convergence'};exec(compile(source,str(original),'exec'),ns);ns['main']()
    folder=OUT/'capture-quality130_raw128';p=folder/'expanded-render.py'
    with p.open('x',encoding='utf-8') as f:f.write(source)
    report={'raw32_source':str(original),'raw32_source_sha256':sha(original),'expanded':str(p),'expanded_sha256':sha(p),
            'only_raw32_scene_change':'Cycles samples32to128, plus output/case identifiers. Denoising remainsFalse.',
            'use_denoising':False,'samples':128,'model_changed':False,'physical_photo_calibration':False}
    with (folder/'diagnostic.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2)


if __name__=='__main__':main()
