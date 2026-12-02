"""New-library palette-only correction; raw GLBs and source facade untouched."""
from pathlib import Path
import copy
import hashlib
import importlib.util
import json
import os
import sys
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-variants06'
PALETTE={
    'open_rail':{'frame':[.055,.065,.06,1],'lower_panel':[.23,.16,.065,1]},
    'glazed_smooth':{'frame':[.40,.42,.39,1],'lower_panel':[.23,.25,.22,1]},
    'glazed_siding':{'frame':[.40,.42,.39,1],'lower_panel':[.23,.25,.22,1],'panel_seams':[.12,.14,.12,1]},
    'glazed_aged':{'frame':[.15,.17,.15,1],'lower_panel':[.17,.105,.045,1],'panel_seams':[.065,.045,.025,1]}}

def main():
    spec=importlib.util.spec_from_file_location('palette06_encode',Path(__file__).with_name('build.py'))
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    target=UNIT/'palette-libraries'
    repeat='--repeat' in sys.argv
    if not repeat:
        assert not target.exists();target.mkdir()
    manifest={}
    for name,colors in PALETTE.items():
        source=UNIT/'raw-a'/(name+'.glb');old,binary=module.caps._read(source.read_bytes());doc=copy.deepcopy(old)
        for material in doc['materials']:
            if material['name'] in colors:material['pbrMetallicRoughness']['baseColorFactor']=colors[material['name']]
        result=module.glb(doc,binary)
        # Exact normalization proof, only explicitly named color fields differ.
        normalized=copy.deepcopy(doc)
        for a,b in zip(old['materials'],normalized['materials']):b['pbrMetallicRoughness']['baseColorFactor']=a['pbrMetallicRoughness']['baseColorFactor']
        assert normalized==old
        restored,blob=module.caps._read(result);assert blob==binary
        path=target/(name+'.glb')
        if repeat:assert result==path.read_bytes()
        else:
            with path.open('xb') as file:file.write(result)
        manifest[name]={'path':str(path),'sha256':hashlib.sha256(result).hexdigest(),'raw_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'color_overrides':colors,'geometry_binary_exact':True}
    if not repeat:
        with (target/'manifest.json').open('x',encoding='utf-8') as f:json.dump(manifest,f,indent=2)
    print('PALETTE_REPEAT_IDENTICAL' if repeat else 'PALETTE_LIBRARY_CREATED',json.dumps(manifest))

if __name__=='__main__':main()
