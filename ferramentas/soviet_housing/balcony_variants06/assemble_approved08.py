"""Finish the pending variants with the exact approved canopy08 shell."""
from pathlib import Path
import copy
import hashlib
import importlib.util
import json
import os
import sys
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-variants06'
NAMES=('open_rail','glazed_smooth','glazed_siding','glazed_aged')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target=UNIT/'approved08-assets'
    repeat='--repeat' in sys.argv
    if not repeat and target.exists():raise RuntimeError('Fresh approved08 asset destination required')
    claim=json.loads((UNIT/'claim.json').read_text())
    assert claim['owner']=='soviet-housing-conversation-video-exterior'
    for path,h in claim['protected'].items():assert sha(path)==h,path
    pointer=json.loads((ROOT/'docs/main/references/soviet-buildings/canopy-wings08.json').read_text())
    approval_path=ROOT/pointer['scoped_visual_approval']['record']
    approval=json.loads(approval_path.read_text())
    assert approval['status']=='scoped_visual_approval_recorded'
    assert approval['model_sha256']==pointer['model_sha256']==sha(pointer['model'])
    spec=importlib.util.spec_from_file_location('approved08_encoder',Path(__file__).with_name('build.py'))
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    old,binary=module.caps._read(Path(pointer['model']).read_bytes());doc=copy.deepcopy(old)
    removed={i for i,n in enumerate(doc['nodes']) if n['name'].startswith('balcony05_') or (n['name'].startswith('balcony_') and not n['name'].endswith(('_slab','_cap')))}
    for scene in doc['scenes']:scene['nodes']=[i for i in scene['nodes'] if i not in removed]
    for node in doc['nodes']:
        if 'children' in node:node['children']=[i for i in node['children'] if i not in removed]
    result=module.glb(doc,binary)
    palette=json.loads((UNIT/'palette-libraries/manifest.json').read_text())
    for name in NAMES:assert sha(palette[name]['path'])==palette[name]['sha256']
    if repeat:
        assert result==(target/'shell.glb').read_bytes()
        print('APPROVED08_SHELL_REPEAT_IDENTICAL',sha(target/'shell.glb'));return
    target.mkdir()
    with (target/'shell.glb').open('xb') as f:f.write(result)
    for name in NAMES:os.link(palette[name]['path'],target/(name+'.glb'))
    manifest={'source_model':pointer['model'],'source_sha256':pointer['model_sha256'],'source_approval':str(approval_path),'source_approval_sha256':sha(approval_path),'scope':'All retained source08 nodes, mesh definitions, images, materials and BIN exact. Only old balcony infill and balcony05 additions inactive. Four final palette libraries unchanged. Canopy approval is scoped, not whole-building approval.','files':{n+'.glb':{'path':str(target/(n+'.glb')),'sha256':sha(target/(n+'.glb'))} for n in ('shell',)+NAMES},'removed_infill_nodes':len(removed),'appearance_approval':False,'campaign_integration':False}
    with (target/'manifest.json').open('x',encoding='utf-8') as f:json.dump(manifest,f,indent=2)
    print('APPROVED08_ASSEMBLY_READY',json.dumps(manifest['files']))


if __name__=='__main__':main()
