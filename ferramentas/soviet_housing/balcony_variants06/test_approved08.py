"""Final accepted-canopy preservation and current native variant delivery."""
from pathlib import Path
import importlib.util
import json
import unittest
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-variants06'
ASSETS=UNIT/'approved08-assets'
VIEW=UNIT/'inspecao-aprovada08'
CAPTURES=UNIT/'captures-delivery08'
spec=importlib.util.spec_from_file_location('accepted08_resource_qa',ROOT/'ferramentas/soviet_housing/khrushchyovka_section01/validate_section.py')
qa=importlib.util.module_from_spec(spec);spec.loader.exec_module(qa)


def active(doc):
    todo=list(doc['scenes'][doc.get('scene',0)]['nodes']);seen=set()
    while todo:
        i=todo.pop();assert i not in seen;seen.add(i);todo.extend(doc['nodes'][i].get('children',[]))
    return seen


class ApprovedCanopyVariants(unittest.TestCase):
    def test_accepted_canopy_and_all_retained_resources_exact(self):
        m=json.loads((ASSETS/'manifest.json').read_text())
        self.assertEqual(qa.sha(m['source_model']),m['source_sha256'])
        self.assertEqual(qa.sha(m['source_approval']),m['source_approval_sha256'])
        approval=json.loads(Path(m['source_approval']).read_text())
        self.assertEqual(approval['status'],'scoped_visual_approval_recorded')
        self.assertEqual(approval['model_sha256'],m['source_sha256'])
        old,binary=qa.read(m['source_model']);new,blob=qa.read(ASSETS/'shell.glb')
        excluded={i for i in active(old) if old['nodes'][i]['name'].startswith('balcony05_') or (old['nodes'][i]['name'].startswith('balcony_') and not old['nodes'][i]['name'].endswith(('_slab','_cap')))}
        self.assertEqual(active(new),active(old)-excluded)
        for i in active(new):self.assertEqual(old['nodes'][i],new['nodes'][i])
        for key in ('meshes','accessors','bufferViews','materials','images','textures'):self.assertEqual(old[key],new[key])
        self.assertEqual(blob,binary)
        qa.resource_check(ASSETS/'shell.glb')

    def test_all_final_links_resources_and_palette_only(self):
        m=json.loads((ASSETS/'manifest.json').read_text())
        for name,record in m['files'].items():
            self.assertEqual(qa.sha(record['path']),record['sha256'])
            runtime=VIEW/('secao_simetrica.glb' if name=='shell.glb' else name)
            self.assertEqual(qa.sha(runtime),record['sha256'])
        palette=json.loads((UNIT/'palette-libraries/manifest.json').read_text())
        for name,record in palette.items():
            a,binary=qa.read(UNIT/'raw-a'/(name+'.glb'));b,blob=qa.read(record['path'])
            self.assertEqual(binary,blob)
            for aa,bb in zip(a['materials'],b['materials']):
                if aa['name'] in record['color_overrides']:self.assertEqual(bb['pbrMetallicRoughness']['baseColorFactor'],record['color_overrides'][aa['name']])
                bb['pbrMetallicRoughness']['baseColorFactor']=aa['pbrMetallicRoughness']['baseColorFactor']
            self.assertEqual(a,b)
            self.assertEqual(qa.sha(ASSETS/(name+'.glb')),record['sha256'])
            qa.resource_check(ASSETS/(name+'.glb'))
        self.assertEqual((VIEW/'balcony_generator.gd').read_bytes(),(ROOT/'ferramentas/soviet_housing/balcony_variants06/balcony_generator_approved08.gd').read_bytes())

    def test_current_native_reports_and_protections(self):
        gen=json.loads((CAPTURES/'generation-validation.json').read_text())
        nav=json.loads((CAPTURES/'validation.json').read_text())
        ui=json.loads((UNIT/'ui-delivery08.json').read_text())
        self.assertTrue(gen['passed'] and gen['checks']>0 and gen['all_four_reachable'] and gen['frame_stability'])
        self.assertTrue(nav['passed'] and nav['checks']>0)
        self.assertTrue(ui['passed'] and ui['real_viewport_button_clicks'] and ui['checks']>0)
        self.assertEqual(len(gen['selection']),8)
        for path,marker in [(CAPTURES/'generation.log','BALCONY_GENERATION_RESULT'),(CAPTURES/'navigation.log','FREE_INSPECTION_RESULT'),(UNIT/'ui-delivery08.log','VARIANTS_UI_RESULT')]:
            text=path.read_text(errors='replace');self.assertIn(marker,text)
            for bad in ('SCRIPT ERROR','ERROR:','Parse Error'):self.assertNotIn(bad,text)
        for path,h in json.loads((UNIT/'claim.json').read_text())['protected'].items():self.assertEqual(qa.sha(path),h)


if __name__=='__main__':unittest.main(verbosity=2)
