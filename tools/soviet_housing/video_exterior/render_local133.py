"""133 actual export reimport under132's exact recorded local presentation."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment133'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    c=json.loads((OUT/'claim.json').read_text())
    for p,v in c['frozen_inputs'].items():assert sha(p)==v,p
    prior=json.loads(Path(c['source_delivery']).read_text());control=prior['capture'];helper=Path(prior['adapter_provenance']['expanded']);assert sha(helper)==prior['adapter_provenance']['expanded_sha256']
    old=helper.read_text();source=old
    changes=[("review-65/environment132'","review-65/environment133'"),
             ("target=Vector(c['presentation']['target'])","target=Vector(control['scene']['target'])"),
             ("camera.location=target+Vector(c['presentation']['camera_offset'])","camera.location=Vector(control['scene']['camera_position'])")]
    for a,b in changes:
        assert source.count(a)==1,a;source=source.replace(a,b,1)
    back=source
    for a,b in reversed(changes):back=back.replace(b,a,1)
    assert back==old
    ns={'__file__':__file__,'__name__':'local133_render','control':control};exec(compile(source,str(helper),'exec'),ns);ns['main']()
    folder=OUT/'capture-after';path=folder/'expanded-render.py'
    with path.open('x',encoding='utf-8') as f:f.write(source)
    actual=json.loads((folder/'manifest.json').read_text());assert actual['scene']==control['scene']
    provenance={'helper':str(helper),'helper_sha256':sha(helper),'expanded':str(path),'expanded_sha256':sha(path),
                'control_model_sha256':control['model_sha256'],'control_render_sha256':control['render_sha256'],
                'camera_rebound_to_exact_recorded_vectors':True,'same_camera_light_material_samples_raw_as132':True}
    with (folder/'adapter-provenance.json').open('x',encoding='utf-8') as f:json.dump(provenance,f,indent=2)


if __name__=='__main__':main()
