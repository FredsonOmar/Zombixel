"""131 matched local camera on actual129 and131; frozen lighting/materials.
Closer camera is presentation-only and is not the photo's calibrated viewpoint.
"""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment131'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    c=json.loads((OUT/'claim.json').read_text())
    for p,v in c['frozen_inputs'].items():assert sha(p)==v,p
    helper=Path(__file__).with_name('render_patch127.py');old=helper.read_text();source=old
    changes=[("review-65/environment127'","review-65/environment131'"),
             ("case=os.environ.get('PATCH127_CASE','control125');assert case in ('control125','candidate127')","case=os.environ.get('LOCAL131_CASE','after');assert case in ('before','after')"),
             ("m=json.loads((OUT/'samples/manifest.json').read_text());row=next(x for x in m['samples'] if x['case']==case)","row=json.loads(Path(c['source129_manifest']).read_text()) if case=='before' else json.loads((OUT/'sample/manifest.json').read_text())"),
             ("assert sha(c['baseline_model'])==c['baseline_model_sha256']","assert sha(c['source_model'])==c['frozen_inputs'][c['source_model']]"),
             ("c['STOP_sha256']","c['frozen_inputs']['C:/Projects/regression-automation/state/STOP']"),
             ('scene.cycles.samples=32;scene.cycles.use_denoising=True','scene.cycles.samples=128;scene.cycles.use_denoising=False'),
             ('scene.render.resolution_x=1000;scene.render.resolution_y=1000','scene.render.resolution_x=800;scene.render.resolution_y=800'),
             ('target=Vector((8.48,-4.5,4.68))',"target=Vector(c['presentation']['target'])"),
             ('target+Vector((-.16,-1.20,.10))',"target+Vector(c['presentation']['camera_offset'])"),
             ("'resolution':[1000,1000]","'resolution':[800,800]")]
    for a,b in changes:
        assert source.count(a)==1,a;source=source.replace(a,b,1)
    back=source
    for a,b in reversed(changes):back=back.replace(b,a,1)
    assert back==old
    ns={'__file__':__file__,'__name__':'local131_render'};exec(compile(source,str(helper),'exec'),ns);ns['main']()
    import os
    folder=OUT/('capture-'+os.environ.get('LOCAL131_CASE','after'));p=folder/'expanded-render.py'
    with p.open('x',encoding='utf-8') as f:f.write(source)
    report={'helper':str(helper),'helper_sha256':sha(helper),'expanded':str(p),'expanded_sha256':sha(p),
            'matched_local_camera':c['presentation'],'denoising':False,'geometry_not_modified_for_render':True}
    with (folder/'adapter-provenance.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2)


if __name__=='__main__':main()
