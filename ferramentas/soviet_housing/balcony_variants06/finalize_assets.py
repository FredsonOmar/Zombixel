"""Bind raw variant libraries to the newer delivered horizontal canopy."""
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

def main():
    spec=importlib.util.spec_from_file_location('variant06_encode',Path(__file__).with_name('build.py'))
    producer=importlib.util.module_from_spec(spec);spec.loader.exec_module(producer)
    p=json.loads((ROOT/'docs/main/references/soviet-buildings/canopy-flat07.json').read_text())
    source=Path(p['model']);raw=source.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==p['model_sha256']
    old,binary=producer.caps._read(raw);doc=copy.deepcopy(old)
    removed={i for i,n in enumerate(doc['nodes']) if n['name'].startswith('balcony05_') or (n['name'].startswith('balcony_') and not n['name'].endswith(('_slab','_cap')))}
    for scene in doc['scenes']:scene['nodes']=[i for i in scene['nodes'] if i not in removed]
    for node in doc['nodes']:
        if 'children' in node:node['children']=[i for i in node['children'] if i not in removed]
    result=producer.glb(doc,binary)
    target=UNIT/'final-assets'
    if '--repeat' in sys.argv:
        assert result==(target/'shell.glb').read_bytes()
        print('FINAL_SHELL_REPEAT_IDENTICAL',hashlib.sha256(result).hexdigest());return
    assert not target.exists()
    target.mkdir()
    with (target/'shell.glb').open('xb') as f:f.write(result)
    for name in NAMES:
        assert (UNIT/'raw-a'/(name+'.glb')).read_bytes()==(UNIT/'raw-b'/(name+'.glb')).read_bytes()
        os.link(UNIT/'raw-a'/(name+'.glb'),target/(name+'.glb'))
    manifest={'source_model':str(source),'source_sha256':p['model_sha256'],'scope':'Active nonbalcony source07 exact, including horizontal canopy; original infills and balcony05 additions inactive. Four coherent libraries from verified raw handoff.','files':{n+'.glb':hashlib.sha256((target/(n+'.glb')).read_bytes()).hexdigest() for n in ('shell',)+NAMES}}
    with (target/'manifest.json').open('x',encoding='utf-8') as f:json.dump(manifest,f,indent=2)
    print('FINAL06_ASSETS_READY',manifest['files'])

if __name__=='__main__':main()
