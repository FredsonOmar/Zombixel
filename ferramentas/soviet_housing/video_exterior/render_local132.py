"""132 imports actual fine mesh with131's exact frozen local camera/light/raw settings."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment132'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    c=json.loads((OUT/'claim.json').read_text())
    for p,v in c['frozen_inputs'].items():assert sha(p)==v,p
    trial=json.loads(Path(c['source131_trial']).read_text());control=next(x for x in trial['captures'] if x['record']['case']=='before');helper=Path(control['provenance']['expanded']);assert sha(helper)==control['provenance']['expanded_sha256']
    old=helper.read_text();source=old
    changes=[("review-65/environment131'","review-65/environment132'"),
             ("case=os.environ.get('LOCAL131_CASE','after');assert case in ('before','after')","case='after'")]
    for a,b in changes:
        assert source.count(a)==1,a;source=source.replace(a,b,1)
    back=source
    for a,b in reversed(changes):back=back.replace(b,a,1)
    assert back==old
    ns={'__file__':__file__,'__name__':'local132_render'};exec(compile(source,str(helper),'exec'),ns);ns['main']()
    folder=OUT/'capture-after';p=folder/'expanded-render.py'
    with p.open('x',encoding='utf-8') as f:f.write(source)
    provenance={'helper':str(helper),'helper_sha256':sha(helper),'expanded':str(p),'expanded_sha256':sha(p),
                'control_capture':c['control_capture'],'control_capture_sha256':sha(c['control_capture']),
                'only_model_output_case_rebound':True,'same_local_camera_light_samples_raw':True}
    with (folder/'adapter-provenance.json').open('x',encoding='utf-8') as f:json.dump(provenance,f,indent=2)


if __name__=='__main__':main()
