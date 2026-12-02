"""Semantic image categories, strict inventory and offline rendering regressions."""
from pathlib import Path
import tempfile
import unittest
import sys
import json
import base64
import gzip
import hashlib
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parent))
import asset_preview_server as preview

SCRATCH = Path('C:/Users/Freds/AppData/Local/hermes/cache/scratch')

class CategoryTests(unittest.TestCase):
    def test_material_helpers_do_not_reclassify_neighboring_sprite_art(self):
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            root = Path(tmp)
            (root/'codigo/mundo').mkdir(parents=True)
            (root/'assets/mixed').mkdir(parents=True)
            for name in ('wall', 'normal', 'street', 'poster'):
                (root/f'assets/mixed/{name}.png').touch()
            (root/'codigo/mundo/world.gd').write_text('''extends Node3D
func surface(path: String):
    var m = StandardMaterial3D.new()
    m.albedo_texture = load(path)
    return m
func build():
    var wall_path = "res://assets/mixed/wall.png"
    var wall = surface(wall_path)
    var m = StandardMaterial3D.new()
    m.normal_texture = preload("res://assets/mixed/normal.png")
    var ground = Sprite2D.new()
    ground.texture = preload("res://assets/mixed/street.png")
''')
            self.assertTrue(hasattr(preview, 'classify_images'), 'catalog has no usage-based image classifier')
            items = {i['source']: i for i in preview.classify_images(root)}
            self.assertEqual({k: v['category'] for k,v in items.items()}, {
                'assets/mixed/wall.png': 'texturas', 'assets/mixed/normal.png': 'texturas',
                'assets/mixed/street.png': 'assets', 'assets/mixed/poster.png': 'imagens'})
            self.assertTrue(items['assets/mixed/wall.png']['evidence'])

    def test_resource_atlas_follows_material_or_sprite_consumer_not_atlas_name(self):
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            root = Path(tmp)
            (root/'assets').mkdir()
            (root/'cenas/prototipos').mkdir(parents=True)
            for name in ('uv_atlas', 'sprite_atlas'):
                (root/f'assets/{name}.png').touch()
            (root/'cenas/prototipos/maps.tres').write_text('''[gd_resource type="StandardMaterial3D" load_steps=3 format=3]
[ext_resource type="Texture2D" path="res://assets/uv_atlas.png" id="1"]
[sub_resource type="AtlasTexture" id="uv"]
atlas = ExtResource("1")
[resource]
albedo_texture = SubResource("uv")
''')
            (root/'cenas/prototipos/art.tscn').write_text('''[gd_scene load_steps=3 format=3]
[ext_resource type="Texture2D" path="res://assets/sprite_atlas.png" id="1"]
[sub_resource type="AtlasTexture" id="sprite"]
atlas = ExtResource("1")
[node name="Character" type="Sprite2D"]
texture = SubResource("sprite")
''')
            items = {i['source']: i['category'] for i in preview.classify_images(root)}
            self.assertEqual(items, {'assets/uv_atlas.png': 'texturas', 'assets/sprite_atlas.png': 'assets'})

    def test_dynamic_sprite_paths_use_real_call_values_not_entire_directory(self):
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            root = Path(tmp)
            (root/'codigo/mundo').mkdir(parents=True)
            (root/'assets/urban').mkdir(parents=True)
            for name in ('crate','poster'):
                (root/f'assets/urban/{name}.png').touch()
            (root/'codigo/mundo/props.gd').write_text('''extends Node2D
func prop(asset: String):
    var sprite = Sprite2D.new()
    sprite.texture = load("res://assets/urban/" + asset + ".png")
func build():
    prop("crate")
''')
            self.assertEqual({i['source']:i['category'] for i in preview.classify_images(root)},
                             {'assets/urban/crate.png':'assets','assets/urban/poster.png':'imagens'})

    def test_real_project_all_material_maps_but_no_sprite_art_are_textures(self):
        root = Path(__file__).resolve().parents[1]
        items = preview.classify_images(root)
        textures = {i['source'] for i in items if i['category'] == 'texturas'}
        expected_material_maps = {p.relative_to(root).as_posix() for p in preview.source_images(root)
                                  if p.parent.name == 'environment_3d'}
        expected_material_maps.add('assets/cartography/paper_background.svg')
        expected_material_maps.update(p.relative_to(root).as_posix() for p in preview.source_images(root)
                                      if p.is_relative_to(root/'assets/residential_quality/textures')
                                      or (p.is_relative_to(root/'assets/residential_quality/plants') and p.parent.name == 'textures'))
        self.assertEqual(textures, expected_material_maps)
        self.assertTrue(all(i['category'] == 'personagens' for i in items if '/actors/' in i['source']))
        expected_sprite_art = {p.relative_to(root).as_posix() for p in preview.source_images(root)
                               if p.parent == root/'assets/urban' and not p.stem.startswith(('survivor_','infected_'))}
        self.assertEqual({i['source'] for i in items if i['category'] == 'assets' and '/urban/' in i['source']},
                         expected_sprite_art)
        expected_characters = {p.relative_to(root).as_posix() for p in preview.source_images(root)
                               if p.parent.name == 'actors' or p.stem.startswith(('survivor_','infected_'))}
        self.assertEqual({i['source'] for i in items if i['category'] == 'personagens'},expected_characters)
        self.assertEqual({i['source'] for i in items},{p.relative_to(root).as_posix() for p in preview.source_images(root)})

    def fixture(self, root):
        from test_catalog_validation import glb, glb_document
        for folder in ('assets/actors', 'assets/environment_3d', 'assets/urban', 'dados/mundo', 'codigo/mundo', 'cenas/prototipos'):
            (root/folder).mkdir(parents=True)
        (root/'dados/mundo/conteudo_mundo.gd').write_text('const CATALOG: Dictionary = {\n "house": {"size": Vector2(1,1)},\n}\n')
        (root/'codigo/mundo/art.gd').write_text('''extends Node3D
func build():
    var m = StandardMaterial3D.new()
    m.albedo_texture = load("res://assets/environment_3d/wall.png")
    var sprite = Sprite2D.new()
    sprite.texture = load("res://assets/urban/street.png")
''')
        for rel in ('actors/survivor_atlas.png','actors/infected_atlas.png','actors/shadow.png','environment_3d/wall.png','urban/street.png'):
            Image.new('RGBA', (4,4), (20,40,60,255)).save(root/'assets'/rel)
        (root/'assets/actors/animations.json').write_text(json.dumps({'size':[40,48],'animations':{}}))
        state = preview.PreviewState(root/'cache', None, root)
        state.interactive_viewer = Path(__file__).with_name('interactive_model_viewer.template.html')
        for path in (state.scene_image,state.model_frames/'campaign-hospital-exterior.png',state.model_frames/'campaign-hospital-corridor.png'):
            Image.new('RGB',(4,4),(50,60,70)).save(path)
        payload = glb(glb_document())
        models = [{'slug':slug,'label':slug,'meshes':1,'sha256':hashlib.sha256(payload).hexdigest()} for slug in sorted(preview.expected_model_ids(root))]
        state.inventory = {'models':models}
        state.viewer_models = {m['slug']:{**m, 'gzip':base64.b64encode(gzip.compress(payload)).decode()} for m in models}
        return state

    def test_render_categories_reconcile_every_source_and_hide_empty_images_tab(self):
        import open_asset_catalog as catalog
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            root = Path(tmp)
            state = self.fixture(root)
            page = preview.make_page(state, lightweight=False)
            self.assertIn('id="tab-texturas"', page, 'material images still mixed into Assets')
            self.assertNotIn('id="tab-imagens"', page)
            standalone = catalog.make_standalone(page,root,state.scene_image.parent)
            inventory = catalog.validate_standalone(standalone,state,root)
            self.assertEqual(len(inventory['images']),8)
            self.assertEqual(len(inventory['image_categories']),5)
            self.assertEqual(len({i['source'] for i in inventory['image_categories']}),5)
            Image.new('RGB',(5,5)).save(root/'assets/reference.jpg')
            page = preview.make_page(state, lightweight=False)
            self.assertIn('id="tab-imagens"', page)
            inventory = catalog.validate_standalone(catalog.make_standalone(page,root,state.scene_image.parent),state,root)
            self.assertEqual(len(inventory['images']),9)
            self.assertEqual(len(inventory['image_categories']),6)

    def test_fingerprint_tracks_classifier_for_onopen_and_server(self):
        import open_asset_catalog as catalog
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            root = Path(tmp)
            self.fixture(root)
            (root/'ferramentas').mkdir()
            classifier = root/'ferramentas/catalog_image_categories.py'
            classifier.write_text('# first classifier')
            state = preview.PreviewState(root/'cache',None,root)
            first = catalog.fingerprint(root), state.fingerprint()
            classifier.write_text('# changed classification')
            self.assertNotEqual(first[0],catalog.fingerprint(root))
            self.assertNotEqual(first[1],state.fingerprint(), 'live/export fingerprint ignores classifier changes')

    def test_validator_rejects_omission_duplicate_relabel_wrong_panel_and_corrupt_bytes(self):
        import open_asset_catalog as catalog
        import re
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            root = Path(tmp)
            state = self.fixture(root)
            page = catalog.make_standalone(preview.make_page(state, lightweight=False),root,state.scene_image.parent)
            image = re.search(r'<img data-source="assets/environment_3d/wall.png"[^>]*>',page)[0]
            variants = {
                'omission': page.replace(image,''),
                'duplicate': page.replace(image,image+image),
                'same_bytes_wrong_id': page.replace('data-source="assets/environment_3d/wall.png"','data-source="assets/urban/street.png"'),
                'relabel': page.replace(image,image.replace('data-category="texturas"','data-category="assets"')),
                'wrong_panel': page.replace('id="panel-texturas"','id="TEMP"').replace('id="panel-assets"','id="panel-texturas"').replace('id="TEMP"','id="panel-assets"'),
                'corrupt': page.replace(image,re.sub(r'src="[^"]+"','src="data:image/png;base64,YmFk"',image)),
                'duplicate_tab': page.replace('</nav>','<button role="tab" aria-controls="panel-texturas">Textures</button></nav>',1),
                'missing_model': re.sub(r'<iframe.*?</iframe>','',page,count=1,flags=re.S),
            }
            for name, invalid in variants.items():
                with self.subTest(name=name), self.assertRaises((ValueError,OSError)):
                    catalog.validate_standalone(invalid,state,root)

    def test_animation_preview_steps_land_on_whole_atlas_cells(self):
        import re
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            root = Path(tmp)
            state = self.fixture(root)
            metadata = (Path(__file__).resolve().parents[1]/'assets/actors/animations.json').read_text()
            (root/'assets/actors/animations.json').write_text(metadata)
            page = preview.make_page(state, lightweight=False)
            clips = re.findall(r'--end:(-?\d+)px;--steps:(\d+)',page)
            self.assertEqual(len(clips),8)
            for end, frames in clips:
                self.assertEqual(int(end),-int(frames)*40, 'steps(n) must move in full-width atlas cells, not split adjacent poses')

if __name__ == '__main__': unittest.main(verbosity=2)
