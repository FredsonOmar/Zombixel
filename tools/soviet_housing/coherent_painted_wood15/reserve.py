"""Reserve confirmed window/balcony-frame finish15, preserving all other roles."""
from pathlib import Path
import importlib.util,json,hashlib,shutil
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/coherent-painted-wood15'
OLD=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-threshold-shadow14'
STYLE=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-painted-wood13'
s=importlib.util.spec_from_file_location('scope15',Path(__file__).with_name('inspect_scope.py'));assert s and s.loader
m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    assert not UNIT.exists(),'Recover existing ownership instead of overwriting'
    assert shutil.disk_usage(ROOT).free>2_000_000_000
    previous=json.loads((OLD/'claim.json').read_text());protected={p:sha(p) for p in previous['protected']}
    for p in [OLD/'delivery.json',OLD/'inspecao/inspection_free.gd',STYLE/'final/secao_madeira_pintada.glb',STYLE/'textures/provenance.json',ROOT/'Ver secao simetrica.vbs']:
        protected[str(p)]=sha(p)
    sources={};scope={}
    for name in ['secao_simetrica','open_rail','open_partial','glazed_smooth','glazed_siding','glazed_aged']:
        source=OLD/'inspecao'/(name+'.glb');sources[name]={'path':str(source),'sha256':sha(source)}
        record=m.inspect(source);roles=record['roles']
        if name=='secao_simetrica':scope[name]={'role':'primary_window_white_frames','selected_count':348,'exclude_name_contains':['sill'],'preserved_sills':26}
        elif name.startswith('glazed_'):scope[name]={'role':'frame','selected_count':roles['frame']['primitives']}
        else:scope[name]={'selected_count':0,'reason':'Metal guards and lower panels excluded'}
    assert sum(v['selected_count'] for v in scope.values())==392
    UNIT.mkdir()
    claim={'unit':'coherent-painted-wood15','owner':'soviet-housing-conversation-video-exterior','scope':'User explicitly chose window and glazed-balcony frames. Pale painted wood style13 only. Preserve all sills, lower panels, metal guards, glass, current doors, geometry, lights and camera correction14. Material choice is an artistic design override, not identification of historical construction.','sources':sources,'targets':scope,'source_viewer':str(OLD/'inspecao'),'style_root':str(STYLE),'style_model':str(STYLE/'final/secao_madeira_pintada.glb'),'style_sha256':sha(STYLE/'final/secao_madeira_pintada.glb'),'protected':protected,'appearance_approval':False,'campaign_integration':False}
    with (UNIT/'claim.json').open('x',encoding='utf-8') as f:json.dump(claim,f,indent=2,ensure_ascii=False)
    print('WOOD15_RESERVED',json.dumps(scope))
if __name__=='__main__':main()
