"""Final shell/source07 exactness, palette-only mutations and resource validity."""
from pathlib import Path
import copy
import importlib.util
import json
import hashlib
import unittest
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-variants06'
spec=importlib.util.spec_from_file_location('final06_resource',ROOT/'ferramentas/soviet_housing/khrushchyovka_section01/validate_section.py')
qa=importlib.util.module_from_spec(spec);spec.loader.exec_module(qa)

def active(doc):
    todo=list(doc['scenes'][doc.get('scene',0)]['nodes']);seen=set()
    while todo:
        i=todo.pop();assert i not in seen;seen.add(i);todo.extend(doc['nodes'][i].get('children',[]))
    return seen

class FinalAssets(unittest.TestCase):
    def test_shell_preserves_delivered_flat07_exact(self):
        m=json.loads((UNIT/'final-assets/manifest.json').read_text())
        self.assertEqual(qa.sha(m['source_model']),m['source_sha256'])
        old,binary=qa.read(m['source_model']);new,blob=qa.read(UNIT/'final-assets/shell.glb')
        excluded={i for i in active(old) if old['nodes'][i]['name'].startswith('balcony05_') or (old['nodes'][i]['name'].startswith('balcony_') and not old['nodes'][i]['name'].endswith(('_slab','_cap')))}
        self.assertEqual(active(new),active(old)-excluded)
        for i in active(new):self.assertEqual(old['nodes'][i],new['nodes'][i])
        for key in ('meshes','accessors','bufferViews','materials','images','textures'):self.assertEqual(old[key],new[key])
        self.assertEqual(blob,binary)
        qa.resource_check(UNIT/'final-assets/shell.glb')

    def test_palette_only_and_actual_runtime_links(self):
        palette=json.loads((UNIT/'palette-libraries/manifest.json').read_text())
        for name,m in palette.items():
            a,binary=qa.read(UNIT/'raw-a'/(name+'.glb'));b,blob=qa.read(m['path'])
            self.assertEqual(binary,blob)
            for aa,bb in zip(a['materials'],b['materials']):
                if aa['name'] in m['color_overrides']:self.assertEqual(bb['pbrMetallicRoughness']['baseColorFactor'],m['color_overrides'][aa['name']])
                bb['pbrMetallicRoughness']['baseColorFactor']=aa['pbrMetallicRoughness']['baseColorFactor']
            self.assertEqual(a,b)
            self.assertEqual(qa.sha(m['path']),m['sha256'])
            self.assertEqual(qa.sha(UNIT/'inspecao'/(name+'.glb')),m['sha256'])
            qa.resource_check(m['path'])
        self.assertEqual(qa.sha(UNIT/'inspecao/secao_simetrica.glb'),qa.sha(UNIT/'final-assets/shell.glb'))

    def test_native_markers_errors_and_protected(self):
        for path,marker in [('captures-final/generation.log','BALCONY_GENERATION_RESULT'),('captures-final/navigation.log','FREE_INSPECTION_RESULT')]:
            text=(UNIT/path).read_text(errors='replace')
            self.assertIn(marker,text)
            for bad in ('SCRIPT ERROR','ERROR:','Parse Error'):self.assertNotIn(bad,text)
        for path,h in json.loads((UNIT/'claim.json').read_text())['protected'].items():self.assertEqual(qa.sha(path),h)

if __name__=='__main__':unittest.main()
