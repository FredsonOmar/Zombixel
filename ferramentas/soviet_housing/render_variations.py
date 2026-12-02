"""Mixar adapter: reuse the existing renderer, two views of one variation per call.
HOUSING_VARIATION_ID must identify one entry in variations-manifest.json.
"""
import os
import sys
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import render

ROOT=HERE.parents[1]
batch=os.environ.get('HOUSING_BATCH','roof')
if batch not in ('roof','volume'):raise ValueError('Unknown HOUSING_BATCH')
OUT=ROOT/('output/soviet-housing-variations' if batch=='roof' else 'output/soviet-housing-volumes')
doc=json.loads((OUT/'variations-manifest.json').read_text(encoding='utf-8'))
identity=os.environ.get('HOUSING_VARIATION_ID')
entry=next((item for item in doc['items'] if item['id']==identity),None)
if entry is None:raise ValueError('Select an existing HOUSING_VARIATION_ID')
expected=ROOT/'assets/environment_3d/soviet_housing'/('bloco_baixo_'+identity+'.glb')
if Path(entry['model']).resolve()!=expected.resolve():raise ValueError('Unexpected model route')
for key in ('HOUSING_ROOF_ONLY','HOUSING_MATERIAL_DETAIL_ONLY','HOUSING_PREVIEW_ONLY'):
    os.environ.pop(key,None)
os.environ['HOUSING_VIEWS']='cobertura,cobertura_detalhe' if batch=='roof' else 'frente,cobertura'
render.OUT=OUT
record=render.render_variant(identity,roof_detail_target=(-20,0,15.3)) if batch=='roof' else render.render_variant(identity,comparison_width=72.65)
if record['model_sha256']!=entry['sha256']:raise RuntimeError('Manifest/source hash mismatch')
(OUT/('render-'+identity+'.json')).write_text(json.dumps(record,indent=2),encoding='utf-8')
print('VARIATION_RENDER_COMPLETE',identity,len(record['renders']))
