"""Manual, offline importer presets for acquired botanical PBR and worn paving.
No network, art generation, watcher or runtime hook. Originals are unchanged.
"""
from pathlib import Path
import hashlib
import re

ROOT = Path(__file__).resolve().parents[1]


def configure(root=ROOT):
    template = (root / 'assets/residential_quality/textures/wood_planks/wood_planks_diff_1k.jpg.import').read_text(encoding='utf-8')
    roles = []
    for species in ('shrub_01', 'shrub_02', 'fern_02', 'periwinkle_plant', 'grass_medium_02', 'searsia_lucida'):
        folder = root / 'assets/residential_quality/plants' / species / 'textures'
        # These explicit slots are the provider's documented channels.
        for slot, role in (('diff', 'color'), ('nor_gl', 'normal'), ('arm', 'packed'), ('albedo_alpha', 'color'), ('opacity', 'mask')):
            extension = '.png' if slot in ('albedo_alpha', 'opacity') else '.jpg'
            path = folder / (species + '_' + slot + '_1k' + extension)
            if path.is_file():
                roles.append((path, role, folder / (species + '_nor_gl_1k.jpg')))
    folder = root / 'assets/residential_quality/textures/dirty_concrete'
    roles.extend((folder / ('dirty_concrete_' + slot + '_1k.jpg'), role, folder / 'dirty_concrete_nor_gl_1k.jpg')
                 for slot, role in (('diff', 'color'), ('nor_gl', 'normal'), ('rough', 'roughness')))
    for path, role, normal in roles:
        source = 'res://' + path.relative_to(root).as_posix()
        destination = 'res://.godot/imported/' + path.name + '-' + hashlib.md5(source.encode()).hexdigest() + '.ctex'
        text = re.sub(r'^uid=.*\n', '', template, flags=re.M)
        text = re.sub(r'^path=.*$', 'path="' + destination + '"', text, flags=re.M)
        text = re.sub(r'^source_file=.*$', 'source_file="' + source + '"', text, flags=re.M)
        text = re.sub(r'^dest_files=.*$', 'dest_files=["' + destination + '"]', text, flags=re.M)
        text = re.sub(r'^compress/normal_map=.*$', 'compress/normal_map=' + ('1' if role == 'normal' else '2'), text, flags=re.M)
        mode = '3' if role == 'packed' else '2' if role == 'roughness' else '1'
        text = re.sub(r'^roughness/mode=.*$', 'roughness/mode=' + mode, text, flags=re.M)
        normal_source = 'res://' + normal.relative_to(root).as_posix() if role in ('packed', 'roughness') else ''
        text = re.sub(r'^roughness/src_normal=.*$', 'roughness/src_normal="' + normal_source + '"', text, flags=re.M)
        target = Path(str(path) + '.import')
        target.write_text(text, encoding='utf-8')
    print('Configured explicit mipmapped PBR texture presets:', len(roles))


if __name__ == '__main__':
    configure()
