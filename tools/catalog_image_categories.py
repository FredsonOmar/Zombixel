"""Read-only semantic inventory: material maps != sprite/illustration artwork.

Trace GDScript assignments/helper arguments and Godot resource references. Paths
are inventory IDs (not content hashes): identical bytes at different source paths
are retained. Unreferenced art stays Imagens; character archives retain their
actor family, including earlier directional art alongside current atlases.
"""
from __future__ import annotations
from collections import defaultdict
from pathlib import Path
import re
import xml.etree.ElementTree as ET

IMAGE_SUFFIXES = {'.png', '.jpg', '.jpeg', '.webp', '.gif', '.bmp', '.svg'}
MATERIAL_SLOT = r'(?:albedo|normal|roughness|metallic|emission|ao|heightmap|detail_albedo|detail_normal|orm|texture_albedo|texture_normal)(?:_texture)?'


def validate_svg(payload: bytes) -> None:
    """Validate static UTF-8 SVG; no DTD, active content or external resources.

    A deliberately small SVG subset, not a browser/sanitizer. Internal fragment
    href/url references and presentation styles work; stylesheets do not.
    """
    text = payload.decode('utf-8-sig')
    if '\x00' in text or re.search(r'<!\s*(?:DOCTYPE|ENTITY)\b|<\?(?!xml\s)', text, re.I):
        raise ValueError('SVG inseguro: DTD/entidade/instrução de processamento')
    encoding = re.search(r'<\?xml\s+[^?]*encoding\s*=\s*[\"\']([^\"\']+)', text, re.I)
    if encoding and encoding[1].lower() not in {'utf-8', 'utf8'}:
        raise ValueError('SVG deve usar UTF-8')
    try:
        document = ET.fromstring(text)
    except ET.ParseError as exc:
        raise ValueError('SVG inválido: XML malformado') from exc
    namespace = '{http://www.w3.org/2000/svg}'
    if document.tag not in {'svg', namespace + 'svg'}:
        raise ValueError('SVG inválido: raiz não é svg')
    allowed = {'svg', 'g', 'defs', 'symbol', 'use', 'a', 'path', 'rect', 'circle',
               'ellipse', 'line', 'polyline', 'polygon', 'text', 'tspan', 'textPath',
               'title', 'desc', 'linearGradient', 'radialGradient', 'stop',
               'clipPath', 'mask', 'pattern', 'marker', 'filter', 'feGaussianBlur',
               'feOffset', 'feColorMatrix', 'feBlend', 'feComposite', 'feFlood',
               'feMerge', 'feMergeNode'}
    presentation = {'fill', 'fill-opacity', 'fill-rule', 'stroke', 'stroke-width',
                    'stroke-opacity', 'stroke-linecap', 'stroke-linejoin',
                    'stroke-miterlimit', 'stroke-dasharray', 'stroke-dashoffset',
                    'opacity', 'color', 'font-family', 'font-size', 'font-weight',
                    'font-style', 'text-anchor', 'dominant-baseline', 'display',
                    'visibility', 'clip-path', 'mask', 'filter', 'stop-color',
                    'stop-opacity', 'paint-order', 'vector-effect'}
    fragment = r'#[^\s\"\'()<>]+'
    for element in document.iter():
        tag = element.tag.removeprefix(namespace)
        if tag not in allowed:
            raise ValueError('SVG inseguro: elemento não permitido ' + tag)
        for attribute, value in element.attrib.items():
            name = attribute.rsplit('}', 1)[-1].lower()
            if name.startswith('on') or attribute == '{http://www.w3.org/XML/1998/namespace}base':
                raise ValueError('SVG inseguro: evento/base externa')
            if name in {'href', 'src'} and not re.fullmatch(fragment, value.strip()):
                raise ValueError('SVG inseguro: referência externa')
            if name == 'style':
                for declaration in value.split(';'):
                    if declaration.strip() and declaration.split(':', 1)[0].strip().lower() not in presentation:
                        raise ValueError('SVG inseguro: estilo não permitido')
            # No CSS escape/comment obfuscation, imports, or nested URL syntax.
            if any(token in value for token in ('\\', '@', '/*')):
                raise ValueError('SVG inseguro: CSS escapado/externo')
            for match in re.finditer(r'url\s*\((.*?)\)', value, re.I):
                target = match[1].strip()
                if len(target) >= 2 and target[0] in '\"\'' and target[-1] == target[0]:
                    target = target[1:-1]
                if not re.fullmatch(fragment, target):
                    raise ValueError('SVG inseguro: URL externa')
            remainder = re.sub(r'url\s*\((.*?)\)', '', value, flags=re.I)
            if re.search(r'url\s*\(', remainder, re.I):
                raise ValueError('SVG inválido: URL malformada')


def source_images(root: Path) -> list[Path]:
    return sorted(p for p in (root/'assets').rglob('*') if p.is_file() and p.suffix.lower() in IMAGE_SUFFIXES)


def classify_images(root: Path) -> list[dict]:
    paths = {p.relative_to(root).as_posix(): p for p in source_images(root)}
    edges = defaultdict(set)
    sinks = []
    dynamic_paths = []
    global_names = {}
    evidence = defaultdict(lambda: defaultdict(set))

    def image_refs(expression, scope, global_scope):
        strings = re.findall(r'[\"\']([^\"\']*)[\"\']', expression)
        found = set()
        for i, value in enumerate(strings):
            if not value.startswith('res://assets/'):
                continue
            template = value.removeprefix('res://')
            if not any(template.lower().endswith(s) for s in IMAGE_SUFFIXES):
                for tail in strings[i+1:]:
                    template += '*' + tail
                    if any(template.lower().endswith(s) for s in IMAGE_SUFFIXES):
                        break
            pattern = re.escape(template)
            pattern = pattern.replace(r'\*', '(.*?)')
            pattern = re.sub(r'%[sd]', '(.*?)', pattern)
            if '(.*?)' in pattern:
                # Resolve dynamic filenames from helper parameters/assignments,
                # not a folder glob that would mark unrelated artwork as used.
                key = '@path:' + scope + ':' + expression
                dynamic_paths.append((key, pattern))
                clean = re.sub(r'[\"\'][^\"\']*[\"\']', '', expression)
                for name in re.findall(r'\b[A-Za-z_]\w*\b', clean):
                    edges[key].update({scope+':'+name, global_scope+':'+name})
                    if name in global_names.get(global_scope, set()):
                        edges[key].add('@property:'+name)
                found.add(key)
            else:
                found.update(p for p in paths if re.fullmatch(pattern, p))
        return found

    def tokens(expr, scope, global_scope):
        literals = image_refs(expr, scope, global_scope)
        literals.update('@literal:' + s for s in re.findall(r'[\"\']([^\"\']*)[\"\']', expr))
        clean = re.sub(r'[\"\'][^\"\']*[\"\']', '', expr)
        identifiers = set(re.findall(r'\b[A-Za-z_]\w*\b', clean))
        return literals | {scope + ':' + v for v in identifiers} | {global_scope + ':' + v for v in identifiers} | {'@property:'+v for v in identifiers & global_names.get(global_scope, set())}

    for source in sorted(p for folder in ('scripts', 'scenes', 'assets') for p in (root/folder).rglob('*') if p.suffix in {'.gd', '.tres', '.tscn'}):
        rel = source.relative_to(root).as_posix()
        text = source.read_text(encoding='utf-8')
        if source.suffix == '.gd':
            global_scope = rel
            global_names[rel] = set(re.findall(r'^(?:var|const)\s+(\w+)', text, re.M))
            scope = global_scope
            functions, lines = {}, []
            for number, line in enumerate(text.splitlines(), 1):
                line = line.split('#', 1)[0]
                function = re.match(r'(?:static\s+)?func\s+(\w+)\((.*?)\)', line)
                if function:
                    scope = rel + '/' + function[1]
                    params = [re.match(r'\s*(\w+)', p)[1] for p in function[2].split(',') if p.strip()]
                    functions[function[1]] = (scope, params)
                lines.append((number, line, scope))
            for number, line, scope in lines:
                location = f'{rel}:{number}'
                assignment = re.search(r'(?<![.=])\b(?:var\s+|const\s+)?(\w+)(?:\s*:\s*\w+)?\s*:?=\s*(.*)', line)
                if assignment and not re.match(r'\s*(?:static\s+)?func\b', line):
                    edges[scope+':'+assignment[1]].update(tokens(assignment[2], scope, global_scope))
                prop_assignment = re.search(r'\b\w+\.(\w+)\s*=\s*(.*)', line)
                if prop_assignment:
                    edges['@property:'+prop_assignment[1]].update(tokens(prop_assignment[2], scope, global_scope))
                material = re.search(r'\.' + MATERIAL_SLOT + r'\s*=\s*(.*)', line)
                sprite = re.search(r'\.(?:texture|atlas)\s*=\s*(.*)', line)
                for role, match in (('texturas', material), ('assets', sprite)):
                    if match:
                        sinks.append((role, tokens(match[1], scope, global_scope), location))
                # Propagate helper inputs to their parameter nodes, preserving
                # literal/variable provenance even across material builders.
                if re.match(r'\s*(?:static\s+)?func\b', line):
                    continue
                for call in re.finditer(r'\b(\w+)\(', line):
                    if call[1] not in functions:
                        continue
                    start, depth, quote = call.end(), 1, None
                    args, part = [], ''
                    for ch in line[start:]:
                        if quote:
                            part += ch
                            if ch == quote: quote = None
                        elif ch in "\"'": quote = ch; part += ch
                        elif ch in '([{': depth += 1; part += ch
                        elif ch in ')]}':
                            depth -= 1
                            if depth == 0:
                                args.append(part); break
                            part += ch
                        elif ch == ',' and depth == 1: args.append(part); part = ''
                        else: part += ch
                    target, params = functions[call[1]]
                    for param, arg in zip(params, args):
                        edges[target+':'+param].update(tokens(arg, scope, global_scope))
        else:
            refs = dict((m[2], m[1].removeprefix('res://')) for m in re.finditer(r'\[ext_resource\s+[^\]]*path="([^"]+)"[^\]]*id="([^"]+)"[^\]]*\]', text))
            section = ''
            for number, line in enumerate(text.splitlines(), 1):
                if line.startswith('['): section = line
                ids = re.findall(r'(?:ExtResource|SubResource)\("([^"]+)"\)', line)
                sub = re.search(r'\bid="([^"]+)"', section)
                nodes = {refs.get(i, rel+':'+i) for i in ids}
                if sub: edges[rel+':'+sub[1]].update(nodes)
                if re.match(r'\s*'+MATERIAL_SLOT+r'\s*=', line):
                    sinks.append(('texturas', nodes, f'{rel}:{number}'))
                elif re.search(r'type="(?:Sprite2D|Sprite3D|AnimatedSprite2D|AnimatedSprite3D|SpriteFrames|TileSetAtlasSource)"', section) and not line.startswith('['):
                    sinks.append(('assets', nodes, f'{rel}:{number}'))
    for key, pattern in dynamic_paths:
        visited, pending, values = set(), list(edges[key]), set()
        while pending:
            node = pending.pop()
            if node in visited or node.startswith('@path:'): continue
            visited.add(node)
            if node.startswith('@literal:'): values.add(node.removeprefix('@literal:'))
            pending.extend(edges[node] - visited)
        for path in paths:
            match = re.fullmatch(pattern, path)
            if match and all(part in values for part in match.groups()):
                edges[key].add(path)
    for role, initial, location in sinks:
        visited, pending = set(), list(initial)
        while pending:
            item = pending.pop()
            if item in visited: continue
            visited.add(item)
            if item in paths: evidence[item][role].add(location)
            pending.extend(edges[item] - visited)
    kinds = {p.stem.removesuffix('_atlas') for p in paths.values() if p.parent.name == 'actors' and p.stem.endswith('_atlas')}
    result = []
    for source, path in paths.items():
        roles = evidence[source]
        character = path.parent.name == 'actors' or any(path.stem.startswith(kind+'_') for kind in kinds)
        category = 'texturas' if 'texturas' in roles else ('personagens' if character else ('assets' if 'assets' in roles else 'imagens'))
        proof = sorted({e for values in roles.values() for e in values})
        if character and category == 'personagens': proof.append('actor artwork family (current atlas / archived directional sprite)')
        result.append({'source': source, 'category': category, 'evidence': proof or ['unreferenced standalone artwork; not a material map']})
    return result
