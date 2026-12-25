"""Engine export and URL gallery helpers. CLI opens the scoped light viewer."""
from __future__ import annotations

import argparse
import base64
import gzip
import hashlib
import html
import json
import mimetypes
import os
import re
import shutil
import socket
import struct
import stat
import subprocess
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

from PIL import Image
from catalog_image_categories import classify_images as _classify_images, source_images, validate_svg

ROOT = Path(__file__).resolve().parents[1]
PREVIEW_SLOWDOWN = 2.0
MODEL_TURN_FRAMES = 12
MODEL_PREVIEWS = {
    "sedan": "Sedã abandonado",
    "tree": "Árvore",
    "water-bottle": "Garrafa de água",
    "supply-can": "Lata de suprimentos",
}
ASSETS = ROOT / "assets"
CAPTURE_SCRIPT = ROOT / "ferramentas" / "asset_preview_capture.gd"
STEAM_GODOT = Path(
    "C:/Program Files (x86)/Steam/steamapps/common/Godot Engine/"
    "godot.windows.opt.tools.64.exe"
)


def resolve_godot() -> Path:
    """Explicit override, existing Steam install, then console binary on PATH."""
    override = os.environ.get("ZOMBIXEL_GODOT")
    if override:
        return Path(override).expanduser().resolve()
    if STEAM_GODOT.is_file():
        return STEAM_GODOT
    for name in ("godot_console.exe", "godot4.exe", "godot.exe", "godot4", "godot"):
        executable = shutil.which(name)
        if executable:
            path = Path(executable)
            console = path.with_name(path.stem + "_console.exe")
            return console if console.is_file() else path
    if os.name == "nt":
        # WinGet's versioned executables need not have a stable command alias.
        packages = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft/WinGet/Packages"
        candidates = sorted(packages.glob("GodotEngine.GodotEngine_*/Godot_v*-stable_win64_console.exe"),
                            key=lambda path: tuple(int(v) for v in re.findall(r"\d+", path.name.split("-stable")[0])),
                            reverse=True)
        if candidates:
            return candidates[0]
    return STEAM_GODOT


GODOT_DEFAULT = resolve_godot()


def default_scratch_dir() -> Path:
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        return Path(local_app_data) / "hermes" / "cache" / "scratch"
    return Path.home() / ".cache" / "hermes" / "scratch"


def remove_capture_stage(stage: Path) -> None:
    # copytree preserves Windows read-only attributes; clear only our disposable
    # copy, never the project assets or their ACLs.
    for path in [*stage.rglob("*"), stage]:
        if not path.is_symlink():
            path.chmod(stat.S_IREAD | stat.S_IWRITE | stat.S_IEXEC)
    shutil.rmtree(stage)


def capture_source_files(project_root: Path) -> list[Path]:
    """Project actual runtime inputs, not unrelated source-art/import libraries.

    Keep all runtime code/scenes/data for Godot's class registry. Follow their literal
    resources and declared dynamic resource directories, including glTF URIs.
    The full catalog fingerprint/inventory still covers original source assets.
    """
    root = project_root.resolve()
    pending = [root / "project.godot"]
    for folder in ("codigo", "cenas", "dados"):
        pending.extend(p for p in (root / folder).rglob("*") if p.is_file())
    pending.extend(root / "ferramentas" / name for name in (
        "asset_preview_capture.gd", "asset_preview_campaign.gd", "export_preview_models.gd"))
    pending.append(root / "tools/importar_bloco_residencial.gd")
    selected: set[Path] = set()
    text_types = {".gd", ".gdshader", ".tscn", ".tres", ".json", ".gltf", ".godot"}
    while pending:
        path = pending.pop().resolve()
        path.relative_to(root)
        if path in selected:
            continue
        if not path.is_file():
            raise FileNotFoundError(f"Required capture input missing: {path}")
        selected.add(path)
        sidecar = Path(str(path) + ".import")
        if sidecar.is_file():
            pending.append(sidecar)
        if path.suffix not in text_types:
            continue
        text = path.read_text(encoding="utf-8-sig")
        for relative in re.findall(r'''["']res://([^"']+)["']''', text):
            if relative.startswith(("output/", ".godot/", "tests/")):
                continue
            # A declared directory or formatted path is an explicit dynamic
            # resource root; copy that root, not its entire sibling library.
            if "%" in relative:
                relative = relative.split("%", 1)[0].rsplit("/", 1)[0] + "/"
            resource = (root / relative).resolve()
            resource.relative_to(root)
            if resource.is_dir():
                pending.extend(p for p in resource.rglob("*") if p.is_file())
            elif resource.is_file():
                pending.append(resource)
            elif relative.startswith("assets/"):
                raise FileNotFoundError(f"Required capture asset missing: {relative}")
        if path.suffix == ".gltf":
            document = json.loads(text)
            for entry in document.get("buffers", []) + document.get("images", []):
                uri = entry.get("uri", "")
                if uri and not uri.startswith("data:"):
                    dependency = (path.parent / unquote(uri)).resolve()
                    dependency.relative_to(root)
                    pending.append(dependency)
    return sorted(selected)


class PreviewState:
    def __init__(self, scratch: Path, godot: str | None, project_root: Path = ROOT) -> None:
        self.project_root = project_root
        self.scene_image = scratch / "asset-preview-3d-live.png"
        self.model_frames = scratch / "asset-preview-model-frames"
        self.model_images = scratch / "asset-preview-models"
        self.interactive_viewer = scratch / "interactive-model-viewer.html"
        self.model_frames.mkdir(parents=True, exist_ok=True)
        self.model_images.mkdir(parents=True, exist_ok=True)
        self.godot = godot
        self.lock = threading.Lock()
        self.stop = threading.Event()
        self.version = self.fingerprint()
        self.capture_status = "Aguardando captura 3D"
        self.campaign_models: dict[str, dict] = {}
        self.viewer_models: dict[str, dict] = {}
        self.inventory: dict = {}
        self.capture_log = scratch / "asset-preview-capture.log"

    def fingerprint(self) -> str:
        # Share the content-based on-open contract, including classifier/tools.
        from open_asset_catalog import fingerprint
        return fingerprint(self.project_root)[:16]

    def capture_scene(self) -> bool:
        if not self.godot or not Path(self.godot).is_file():
            with self.lock:
                self.capture_status = "Godot não encontrado; captura 3D anterior preservada"
            return False
        # Avoid nesting imported filenames below a generation ID on Windows.
        parent = self.model_frames.parent
        output = self.project_root / "output"
        if os.name == "nt" and parent.is_relative_to(output):
            parent = output
        stage = Path(tempfile.mkdtemp(prefix="ap-", dir=parent))
        env = os.environ.copy()
        env["ASSET_PREVIEW_CAPTURE_PATH"] = str(stage / "scene.png")
        env["ASSET_PREVIEW_MODEL_DIR"] = str(stage)
        env["MODEL_PREVIEW_EXPORT_DIR"] = str(stage)
        # Engine imports/UIDs and all exports stay in an ephemeral source copy.
        project = stage / "p"
        project.mkdir()
        try:
            for source in capture_source_files(self.project_root):
                destination = project / source.relative_to(self.project_root.resolve())
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, destination)
        except (OSError, ValueError) as exc:
            self.capture_log.write_text(str(exc), encoding="utf-8")
            self.capture_status = f"Falha ao preparar fontes reais da captura: {exc}"
            remove_capture_stage(stage)
            return False
        command = [
            self.godot,
            "--minimized",
            "--path",
            str(project),
            "--audio-driver",
            "Dummy",
            "--script",
            "res://ferramentas/asset_preview_capture.gd",
        ]
        try:
            logs = []
            commands = [
                [self.godot, "--headless", "--path", str(project), "--editor", "--import"],
                [self.godot, "--headless", "--path", str(project), "--audio-driver", "Dummy", "--script", "res://ferramentas/export_preview_models.gd"],
                command,
            ]
            for invocation in commands:
                result = subprocess.run(invocation, cwd=project, env=env,
                                        capture_output=True, text=True, encoding="utf-8",
                                        timeout=180, check=False)
                logs.append("COMMAND " + repr(invocation) + "\n" + result.stdout + "\n" + result.stderr)
                if result.returncode != 0 or re.search(r"(?:SCRIPT ERROR:|ERROR:)", logs[-1]):
                    break
                if len(logs) == 2:
                    # Fail before spending a graphical capture on incomplete or
                    # corrupt legacy exports. Never reuse a previous GLB.
                    for slug in MODEL_PREVIEWS:
                        validate_glb((stage / (slug + ".glb")).read_bytes())
        except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
            self.capture_log.write_text("\n".join(logs) + "\n" + str(exc), encoding="utf-8")
            with self.lock:
                self.capture_status = f"Falha ao atualizar captura 3D: {exc}"
            remove_capture_stage(stage)
            return False
        output = "\n".join(logs).strip()
        self.capture_log.write_text(output, encoding="utf-8")
        ok = result.returncode == 0 and (stage / "scene.png").is_file() and not re.search(r"(?:SCRIPT ERROR:|ERROR:)", output)
        if ok:
            try:
                self._assemble_model_turntables(stage, stage)
                manifest_path = stage / "campaign-models.json"
                campaign_entries = json.loads(manifest_path.read_text(encoding="utf-8"))
                models = {}
                inventory = []
                entries = [{"slug": slug, "label": label, "file": slug + ".glb",
                            "source": "cenas/prototipos/survival_prototype.tscn / codigo/mundo/isometric_world_3d.gd",
                            "description": "Modelo real do runtime exportado nesta geração"}
                           for slug, label in MODEL_PREVIEWS.items()] + campaign_entries
                for entry in entries:
                    slug = entry["slug"]
                    if slug in models or entry["file"] != slug + ".glb":
                        raise ValueError(f"Inventário duplicado ou caminho inválido: {slug}")
                    payload = (stage / entry["file"]).read_bytes()
                    meshes = validate_glb(payload)
                    if "meshes" in entry and entry["meshes"] != meshes:
                        raise ValueError(f"Contagem de malhas inconsistente: {slug}")
                    metadata = {**entry, "meshes": meshes, "sha256": hashlib.sha256(payload).hexdigest()}
                    inventory.append(metadata)
                    models[slug] = {**metadata, "gzip": base64.b64encode(gzip.compress(payload, mtime=0)).decode("ascii")}
                expected = expected_model_ids(self.project_root)
                if set(models) != expected:
                    raise ValueError(f"Inventário incompleto: esperado {sorted(expected)}, obtido {sorted(models)}")
                # Publish only after all frames/GLBs are complete. Existing scene
                # images remain available throughout the expensive recapture.
                for generated in stage.iterdir():
                    if generated.is_dir():
                        continue
                    destination = self.scene_image if generated.name == "scene.png" else ((self.model_images if generated.suffix == ".webp" else self.model_frames) / generated.name)
                    os.replace(generated, destination)
                with self.lock:
                    self.viewer_models = models
                    self.campaign_models = {slug: entry for slug, entry in models.items() if slug.startswith("campaign-")}
                    self.inventory = {"models": inventory, "unit": "4 runtime props + 1 representative per campaign CATALOG kind + available cartography create_prop kinds; internal mesh parts/collisions are not separate models, and GLBs are derived previews, not source assets"}
                status = f"Cena 3D e {len(models)} modelos reais atualizados das fontes atuais"
            except (OSError, ValueError, KeyError) as exc:
                ok = False
                status = f"Falha ao montar as prévias dos modelos: {exc}"
        else:
            tail = output[-350:].replace("\n", " ")
            status = f"Falha na captura 3D (exit {result.returncode}): {tail}"
        with self.lock:
            self.capture_status = status
        remove_capture_stage(stage)
        return ok

    def _assemble_model_turntables(self, source: Path | None = None, destination: Path | None = None) -> None:
        source = source or self.model_frames
        destination = destination or self.model_images
        for slug in MODEL_PREVIEWS:
            frames: list[Image.Image] = []
            for frame_index in range(MODEL_TURN_FRAMES):
                frame_path = source / f"{slug}-{frame_index:02d}.png"
                if not frame_path.is_file():
                    raise OSError(f"captura ausente: {frame_path.name}")
                with Image.open(frame_path) as image:
                    frames.append(image.convert("RGBA"))
            output = destination / f"{slug}.webp"
            try:
                frames[0].save(
                    output,
                    format="WEBP",
                    save_all=True,
                    append_images=frames[1:],
                    duration=140,
                    loop=0,
                    lossless=True,
                    method=4,
                )
            finally:
                for frame in frames:
                    frame.close()


    def status(self) -> dict[str, str]:
        with self.lock:
            return {"version": self.version, "capture": self.capture_status}


def pngs_in(folder: Path) -> list[Path]:
    if not folder.exists():
        return []
    return sorted(path for path in folder.rglob("*.png") if path.is_file())


def classify_images(root: Path) -> list[dict]:
    """Keep established categories; add explicit residential/glTF map evidence."""
    inventory = _classify_images(root)
    by_source = {item['source']: item for item in inventory}
    factory = root / 'codigo/mundo/residencial/residential_materials.gd'
    provenance = root / 'assets/residential_quality/PROVENANCE.json'
    if factory.is_file() and provenance.is_file():
        text = factory.read_text(encoding='utf-8')
        roles = json.loads(provenance.read_text(encoding='utf-8')).get('factory_texture_roles', {})
        slots = {'diffuse': 'albedo_texture', 'normal_opengl': 'normal_texture', 'roughness': 'roughness_texture'}
        for source, role in roles.items():
            slot = slots.get(role)
            if source in by_source and slot and slot in text:
                item = by_source[source]
                item['category'] = 'texturas'
                usage = 'referenciado na fábrica atual' if 'res://' + source in text else 'mapa documentado preservado; uso atual não implícito'
                item['evidence'] = [f'codigo/mundo/residencial/residential_materials.gd::{slot} ({role}; {usage}); assets/residential_quality/PROVENANCE.json::factory_texture_roles']
    assets = (root / 'assets').resolve()
    for gltf in sorted((root / 'assets').rglob('*.gltf')):
        document = json.loads(gltf.read_text(encoding='utf-8'))
        for index, image in enumerate(document.get('images', [])):
            uri = image.get('uri')
            if not isinstance(uri, str): continue  # Embedded bufferView, not a loose original.
            url = urlsplit(uri)
            if url.scheme or url.netloc or url.query or url.fragment: continue
            path = (gltf.parent / unquote(url.path)).resolve()
            try:
                path.relative_to(assets)
                source = path.relative_to(root.resolve()).as_posix()
            except ValueError:
                continue  # External paths never become catalog routes.
            if source in by_source:
                item = by_source[source]
                item['category'] = 'texturas'
                item['evidence'] = [f'{gltf.relative_to(root).as_posix()}::images[{index}].uri']
    if provenance.is_file():
        recorded = json.loads(provenance.read_text(encoding='utf-8'))
        for asset in recorded.get('assets', []):
            for role, record in asset.get('maps', {}).items():
                source = record.get('path')
                if source in by_source:
                    item = by_source[source]
                    proof = item['evidence'] if item['category'] == 'texturas' else []
                    item['category'] = 'texturas'
                    item['evidence'] = proof + [f'assets/residential_quality/PROVENANCE.json::assets[{asset["asset_id"]}].maps.{role} (original preservado; uso em runtime não implícito)']
        for derivative in recorded.get('color_derivatives', []):
            source = derivative.get('path')
            original = derivative.get('derived_from')
            if (derivative.get('role') == 'diffuse' and source in by_source
                    and original in by_source and by_source[original]['category'] == 'texturas'):
                by_source[source]['category'] = 'texturas'
                by_source[source]['evidence'] = ['assets/residential_quality/PROVENANCE.json::color_derivatives (albedo calibrado preservado; uso atual não implícito)']
    plants_provenance = root / 'assets/residential_quality/plants/PROVENANCE.json'
    if plants_provenance.is_file():
        recorded = json.loads(plants_provenance.read_text(encoding='utf-8'))
        for derivation in recorded.get('derivations', []):
            source = derivation.get('path')
            if source not in by_source or 'alpha from original opacity' not in derivation.get('operation', ''):
                continue
            output = root / source
            inputs = [(output.parent / name).resolve() for name in derivation.get('inputs', [])]
            input_sources = []
            for path in inputs:
                try:
                    path.relative_to(assets)
                    input_sources.append(path.relative_to(root.resolve()).as_posix())
                except ValueError:
                    continue
            # A documented alpha-composite derived from a real glTF map, not
            # a filename/folder blanket that could hide unrelated reference art.
            if any(s in by_source and by_source[s]['category'] == 'texturas' for s in input_sources):
                for related in [source, *input_sources]:
                    if related in by_source:
                        by_source[related]['category'] = 'texturas'
                        by_source[related]['evidence'] = ['assets/residential_quality/plants/PROVENANCE.json::derivations (diffuse + opacity para albedo RGBA)']
    return inventory


def scene_capture_specs(root: Path) -> list[tuple[str, str, str]]:
    """Authoritative scene inventory shared by HTML, manifest and allowlist."""
    specs = [
        ('capture/0', '/scene.png', 'asset-preview-3d-live.png'),
        ('capture/1', '/campaign-scene/campaign-hospital-exterior.png', 'asset-preview-model-frames/campaign-hospital-exterior.png'),
        ('capture/2', '/campaign-scene/campaign-hospital-corridor.png', 'asset-preview-model-frames/campaign-hospital-corridor.png'),
    ]
    if (root / 'cenas/prototipos/residential_quality.tscn').is_file():
        specs.append(('capture/3', '/campaign-scene/residential-quality.png', 'asset-preview-model-frames/residential-quality.png'))
    return specs


def expected_model_ids(root: Path) -> set[str]:
    source = (root / "dados/mundo/conteudo_mundo.gd").read_text(encoding="utf-8")
    block = re.search(r"const CATALOG: Dictionary = \{(.*?)\n\}", source, re.DOTALL)
    if not block:
        raise ValueError("Não foi possível descobrir conteudo_mundo.gd::CATALOG")
    kinds = re.findall(r'^\s*"([a-z][a-z0-9_-]*)":\s*\{"size":', block[1], re.MULTILINE)
    if not kinds or len(kinds) != len(set(kinds)):
        raise ValueError("Inventário CATALOG vazio ou duplicado")
    expected = set(MODEL_PREVIEWS) | {"campaign-" + kind for kind in kinds}
    # Preview GLBs are derived outputs, never proof that an asset source exists.
    if (root / "codigo/mundo/cartography_props.gd").is_file():
        expected.update("cartography-" + kind for kind in ("map", "paper", "pencil", "pen"))
    shelter_source = root / "codigo/sistema/expedition_campaign.gd"
    if shelter_source.is_file() and "func _build_shelter_bed_visual(" in shelter_source.read_text(encoding="utf-8"):
        expected.add("shelter-bed")
    if (root / "codigo/mundo/residencial/residential_house_detail.gd").is_file():
        expected.add("residential-house")
    return expected


def validate_glb(payload: bytes) -> int:
    """Reject truncated/empty/external-resource GLBs before embedding/publish."""
    if len(payload) < 20 or payload[:4] != b"glTF":
        raise ValueError("GLB inválido: cabeçalho")
    version, total = struct.unpack_from("<II", payload, 4)
    if version != 2 or total != len(payload):
        raise ValueError("GLB inválido: versão/tamanho")
    cursor, chunks = 12, []
    while cursor < total:
        if cursor + 8 > total:
            raise ValueError("GLB inválido: chunk truncado")
        size, kind = struct.unpack_from("<II", payload, cursor)
        cursor += 8
        if size % 4 or cursor + size > total:
            raise ValueError("GLB inválido: limites do chunk")
        chunks.append((kind, payload[cursor:cursor + size]))
        cursor += size
    if not chunks or chunks[0][0] != 0x4e4f534a:
        raise ValueError("GLB inválido: JSON ausente")
    document = json.loads(chunks[0][1])
    meshes = document.get("meshes", [])
    nodes = document.get("nodes", [])
    count = sum(1 for node in nodes if "mesh" in node)
    if not meshes or count == 0 or not document.get("scenes"):
        raise ValueError("GLB vazio: malhas/cena ausentes")
    scenes = document["scenes"]
    scene_index = document.get("scene", 0)
    if type(scene_index) is not int or not 0 <= scene_index < len(scenes):
        raise ValueError("GLB inválido: índice de cena")
    for scene in scenes:
        if any(type(index) is not int or not 0 <= index < len(nodes) for index in scene.get("nodes", [])):
            raise ValueError("GLB inválido: node da cena ausente")
    for node in nodes:
        if "mesh" in node and (type(node["mesh"]) is not int or not 0 <= node["mesh"] < len(meshes)):
            raise ValueError("GLB inválido: índice de malha")
        if any(type(index) is not int or not 0 <= index < len(nodes) for index in node.get("children", [])):
            raise ValueError("GLB inválido: node filho ausente")
    binaries = [data for kind, data in chunks if kind == 0x004e4942]
    buffers = document.get("buffers", [])
    if len(buffers) != 1 or not binaries or "uri" in buffers[0] or buffers[0]["byteLength"] > len(binaries[0]):
        raise ValueError("GLB inválido: buffer ausente/externo")
    views = document.get("bufferViews", [])
    for view in views:
        if view.get("buffer", 0) != 0 or view.get("byteOffset", 0) < 0 or view.get("byteLength", 0) <= 0 or view.get("byteOffset", 0) + view["byteLength"] > buffers[0]["byteLength"]:
            raise ValueError("GLB inválido: limites de bufferView")
    accessors = document.get("accessors", [])
    component_bytes = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}
    dimensions = {"SCALAR": (1, 1), "VEC2": (1, 2), "VEC3": (1, 3), "VEC4": (1, 4),
                  "MAT2": (2, 2), "MAT3": (3, 3), "MAT4": (4, 4)}
    for accessor in accessors:
        view_index = accessor.get("bufferView")
        size = component_bytes.get(accessor.get("componentType"))
        shape = dimensions.get(accessor.get("type"))
        offset, length = accessor.get("byteOffset", 0), accessor.get("count")
        if (type(view_index) is not int or not 0 <= view_index < len(views) or not size or not shape
                or type(offset) is not int or offset < 0 or type(length) is not int or length <= 0):
            raise ValueError("GLB inválido: accessor ausente/inválido")
        view = views[view_index]
        columns, rows = shape
        column_bytes = rows * size
        if columns > 1:
            column_bytes = (column_bytes + 3) // 4 * 4
        element_bytes = columns * column_bytes
        stride = view.get("byteStride", element_bytes)
        if (type(stride) is not int or stride < element_bytes or stride % size or offset % size
                or offset + stride * (length - 1) + element_bytes > view["byteLength"]):
            raise ValueError("GLB inválido: accessor ultrapassa bufferView/alinhamento")
    for mesh in meshes:
        if not mesh.get("primitives"):
            raise ValueError("GLB vazio: primitivas ausentes")
        for primitive in mesh["primitives"]:
            position = primitive.get("attributes", {}).get("POSITION")
            if type(position) is not int or not 0 <= position < len(accessors) or accessors[position].get("count", 0) <= 0:
                raise ValueError("GLB vazio: posições ausentes")
    if any("uri" in image for image in document.get("images", [])):
        raise ValueError("GLB inválido: textura externa")
    return count


def glb_statistics(payload: bytes) -> dict:
    """Describe the default glTF scene, with conservative static world bounds.

    Call after validate_glb. Counts include each referenced mesh instance;
    materials/textures count definitions in the file, not GPU draw calls.
    """
    from itertools import product
    length = struct.unpack_from("<I", payload, 12)[0]
    doc = json.loads(payload[20:20 + length])
    cursor = 20 + length
    while cursor < len(payload):
        chunk_size, kind = struct.unpack_from("<II", payload, cursor)
        if kind == 0x004e4942:
            binary = memoryview(payload)[cursor+8:cursor+8+chunk_size]
            break
        cursor += 8 + chunk_size
    else:
        raise ValueError("GLB binary chunk missing")
    accessors, views = doc["accessors"], doc["bufferViews"]
    meshes, nodes = doc["meshes"], doc["nodes"]
    # Matrices are column-major, matching glTF.
    identity = (1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1)
    def multiply(a, b):
        return tuple(sum(a[k*4+r]*b[c*4+k] for k in range(4)) for c in range(4) for r in range(4))
    def transform(node):
        if "matrix" in node:
            return node["matrix"]
        x,y,z,w = node.get("rotation", (0,0,0,1))
        sx,sy,sz = node.get("scale", (1,1,1))
        tx,ty,tz = node.get("translation", (0,0,0))
        return ((1-2*y*y-2*z*z)*sx, (2*x*y+2*z*w)*sx, (2*x*z-2*y*w)*sx, 0,
                (2*x*y-2*z*w)*sy, (1-2*x*x-2*z*z)*sy, (2*y*z+2*x*w)*sy, 0,
                (2*x*z+2*y*w)*sz, (2*y*z-2*x*w)*sz, (1-2*x*x-2*y*y)*sz, 0,
                tx,ty,tz,1)
    bounds_cache = {}
    def local_bounds(index):
        if index in bounds_cache:
            return bounds_cache[index]
        a = accessors[index]
        if a["type"] != "VEC3" or a["componentType"] != 5126 or "sparse" in a:
            return None
        if "min" in a and "max" in a:
            result = (a["min"], a["max"])
        else:
            view = views[a["bufferView"]]
            start = view.get("byteOffset",0)+a.get("byteOffset",0)
            stride = view.get("byteStride",12)
            low, high = [float("inf")]*3, [-float("inf")]*3
            for i in range(a["count"]):
                for axis, value in enumerate(struct.unpack_from("<3f",binary,start+i*stride)):
                    low[axis] = min(low[axis],value)
                    high[axis] = max(high[axis],value)
            result = (low,high)
        bounds_cache[index] = result
        return result
    low, high = [float("inf")]*3, [-float("inf")]*3
    counts = {"mesh_instances":0,"primitives":0,"vertices":0,"triangles":0,
              "materials":len(doc.get("materials",[])),"textures":len(doc.get("textures",[])),
              "bytes":len(payload)}
    complete_bounds = True
    def visit(index, parent, ancestors):
        nonlocal complete_bounds
        if index in ancestors:
            raise ValueError("GLB scene contains a cycle")
        node = nodes[index]
        matrix = multiply(parent,transform(node))
        if "mesh" in node:
            counts["mesh_instances"] += 1
            if "skin" in node or "EXT_mesh_gpu_instancing" in node.get("extensions",{}):
                complete_bounds = False
            for primitive in meshes[node["mesh"]]["primitives"]:
                counts["primitives"] += 1
                pos = primitive["attributes"]["POSITION"]
                vertices = accessors[pos]["count"]
                counts["vertices"] += vertices
                elements = accessors[primitive["indices"]]["count"] if "indices" in primitive else vertices
                mode = primitive.get("mode",4)
                counts["triangles"] += elements//3 if mode==4 else max(0,elements-2) if mode in (5,6) else 0
                box = local_bounds(pos)
                if box is None or primitive.get("targets"):
                    complete_bounds = False
                    continue
                for corner in product(*zip(*box)):
                    for axis in range(3):
                        value = sum(matrix[k*4+axis]*corner[k] for k in range(3))+matrix[12+axis]
                        low[axis] = min(low[axis],value)
                        high[axis] = max(high[axis],value)
        for child in node.get("children",[]):
            visit(child,matrix,ancestors|{index})
    for index in doc["scenes"][doc.get("scene",0)].get("nodes",[]):
        visit(index,identity,set())
    import math
    counts["bounds_m"] = ([max(0,hi-lo) for lo,hi in zip(low,high)]
                           if complete_bounds and all(math.isfinite(v) for v in low+high) else None)
    return counts


def glb_material_inventory(payload: bytes) -> list:
    """Report authored glTF metallic-roughness values, including spec defaults."""
    length = struct.unpack_from("<I", payload, 12)[0]
    doc = json.loads(payload[20:20+length])
    textures, images = doc.get("textures",[]), doc.get("images",[])
    def texture_info(info):
        if info is None:
            return None
        index = info["index"]
        if type(index) is not int or not 0 <= index < len(textures):
            raise ValueError("Invalid material texture index")
        texture = textures[index]
        extensions = texture.get("extensions",{})
        source = texture.get("source")
        for ext in ("KHR_texture_basisu","EXT_texture_webp","MSFT_texture_dds"):
            if ext in extensions:
                source = extensions[ext].get("source",source)
                break
        image = images[source] if type(source) is int and 0 <= source < len(images) else {}
        transform = info.get("extensions",{}).get("KHR_texture_transform",{})
        return {"texture":index,"image":source,"name":image.get("name",""),
                "texcoord":transform.get("texCoord",info.get("texCoord",0)),
                "mime":image.get("mimeType",""),
                "preview":bool("bufferView" in image and image.get("mimeType") in
                               ("image/png","image/jpeg","image/webp"))}
    result = []
    for index, material in enumerate(doc.get("materials",[])):
        pbr = material.get("pbrMetallicRoughness",{})
        mode = material.get("alphaMode","OPAQUE")
        result.append({"index":index,"name":material.get("name") or f"Material {index+1}",
                       "base_color":pbr.get("baseColorFactor",[1,1,1,1]),
                       "metallic":pbr.get("metallicFactor",1),
                       "roughness":pbr.get("roughnessFactor",1),
                       "emissive":material.get("emissiveFactor",[0,0,0]),
                       "normal_scale":material.get("normalTexture",{}).get("scale",1),
                       "occlusion_strength":material.get("occlusionTexture",{}).get("strength",1),
                       "alpha_mode":mode,"alpha_cutoff":material.get("alphaCutoff",.5) if mode=="MASK" else None,
                       "double_sided":material.get("doubleSided",False),
                       "extensions":sorted(material.get("extensions",{})),
                       "maps":{key:texture_info(info) for key,info in
                               (("base_color",pbr.get("baseColorTexture")),
                                ("metallic_roughness",pbr.get("metallicRoughnessTexture")),
                                ("normal",material.get("normalTexture")),
                                ("occlusion",material.get("occlusionTexture")),
                                ("emissive",material.get("emissiveTexture")))}})
    return result


def glb_image(payload: bytes, index: int):
    """Return a bounded embedded raster image, never an external URI."""
    length = struct.unpack_from("<I",payload,12)[0]
    doc = json.loads(payload[20:20+length])
    images = doc.get("images",[])
    if not 0 <= index < len(images):
        raise ValueError("Invalid image index")
    image = images[index]
    mime = image.get("mimeType")
    if mime not in ("image/png","image/jpeg","image/webp") or "uri" in image:
        raise ValueError("Unsupported embedded image")
    view = doc["bufferViews"][image["bufferView"]]
    cursor = 20+length
    while cursor < len(payload):
        size, kind = struct.unpack_from("<II",payload,cursor)
        if kind == 0x004e4942:
            start = view.get("byteOffset",0)
            end = start+view["byteLength"]
            if view.get("buffer",0)!=0 or not 0<=start<end<=size:
                raise ValueError("Invalid embedded image bounds")
            return payload[cursor+8+start:cursor+8+end],mime
        cursor += 8+size
    raise ValueError("GLB binary chunk missing")


def _interactive_model_card(template: str, slug: str, label: str, model: dict[str, str]) -> str:
    if not template:
        comparison = json.dumps({"slug":slug,"label":label,"statistics":model.get("statistics",{}),
                                 "references":[{"url":r["url"],"label":r["label"],"kind":r["kind"]} for r in model.get("godot_references",[])],
                                 "materials":[{"name":m["name"],"metallic":m["metallic"],"roughness":m["roughness"]}
                                              for m in model.get("materials",[])]},ensure_ascii=False)
        return (f'<figure data-comparison="{html.escape(comparison)}" class="model-card interactive-model-card" data-search="{html.escape(label + ' ' + slug + ' ' + model.get('source', ''))}"><div class="model-stage">'
                f'<iframe class="interactive-viewer" title="Prévia 3D: {html.escape(label)}" '
                f'sandbox="allow-scripts allow-same-origin" referrerpolicy="no-referrer" '
                f'data-src="/viewer/{html.escape(slug)}" hidden></iframe>'
                f'<div class="gallery-placeholder" aria-hidden="true">Pr\u00e9via sob demanda</div></div>'
                f'<figcaption>{html.escape(label)}<button type="button" class="inspect-model" aria-label="Inspecionar {html.escape(label)}">Inspecionar 3D</button></figcaption></figure>')
    models_json = json.dumps({slug: model}, ensure_ascii=False, separators=(",", ":"))
    viewer_document, count = re.subn(
        r'(<script id="viewer-models" type="application/json">).*?(</script>)',
        lambda match: f"{match.group(1)}{models_json}{match.group(2)}",
        template,
        count=1,
        flags=re.DOTALL,
    )
    if count != 1:
        raise ValueError(f"Não foi possível preparar o modelo {slug}")
    frame = (
        f'<iframe class="interactive-viewer" title="Prévia 3D: {html.escape(label)}" '
        f'sandbox="allow-scripts" referrerpolicy="no-referrer" '
        f'srcdoc="{html.escape(viewer_document, quote=True)}"></iframe>'
    )
    return (
        f'<figure class="model-card interactive-model-card" data-search="{html.escape(label + ' ' + slug + ' ' + model.get('source', ''))}"><div class="model-stage">{frame}</div>'
        f'<figcaption>{html.escape(label)}</figcaption></figure>'
    )


COMPARISON_MARKUP = """
<style>
#model-comparison{width:min(1200px,94vw);max-width:94vw;max-height:94vh;padding:16px;border:1px solid var(--border);border-radius:8px;color:var(--foreground);background:var(--card);overflow:auto}
#model-comparison::backdrop{background:rgba(0,0,0,.72)}
.compare-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
.compare-grid label{display:block;font-size:.85rem}.compare-grid select{display:block;width:100%;margin:4px 0 8px}
.compare-stage{height:clamp(180px,40vh,460px);background:#fff;border:1px solid var(--border)}
.compare-stage iframe{display:block;width:100%;height:100%;border:0}
.compare-tools{display:flex;align-items:center;flex-wrap:wrap;gap:8px;margin:10px 0}
.compare-button{padding:7px 10px;border:1px solid var(--border);border-radius:5px;background:var(--card);color:var(--foreground);font:inherit;cursor:pointer}
.compare-button:disabled{opacity:.55;cursor:default}.compare-button:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.compare-table{width:100%;border-collapse:collapse;table-layout:fixed;font-size:.85rem}.compare-table th,.compare-table td{text-align:left;padding:7px 5px;border-bottom:1px solid var(--border);overflow-wrap:anywhere;vertical-align:top}
.compare-table td{font-variant-numeric:tabular-nums}.compare-table th:first-child{width:32%}
@media(max-width:540px){#model-comparison{padding:8px}.compare-grid{gap:5px}.compare-stage{height:220px}.compare-grid select{padding:4px;font-size:.8rem}}
</style>
<dialog id="model-comparison" aria-labelledby="compare-title">
<div class="inspector-header"><h2 id="compare-title">Comparar modelos 3D</h2><button type="button" id="compare-close" class="compare-button" autofocus>Fechar</button></div>
<p class="note">Cada modelo &#233; enquadrado individualmente. Zoom relativo; dimens&#245;es na tabela.</p>
<div class="compare-grid">
<div><label for="compare-a">Modelo A</label><select id="compare-a"></select><div class="compare-stage" id="compare-stage-a"></div></div>
<div><label for="compare-b">Modelo B</label><select id="compare-b"></select><div class="compare-stage" id="compare-stage-b"></div></div>
</div>
<div class="compare-tools"><label><input type="checkbox" id="compare-sync" checked> Sincronizar c&#226;meras</label>
<button type="button" class="compare-button" data-compare-view="three-quarter">Perspectiva</button>
<button type="button" class="compare-button" data-compare-view="front">Frontal</button>
<button type="button" class="compare-button" data-compare-view="top">Superior</button>
<button type="button" class="compare-button" data-compare-view="three-quarter">Reiniciar</button></div>
<p id="compare-status" role="status" aria-live="polite"></p>
<table class="compare-table"><thead><tr><th scope="col">Propriedade</th><th scope="col" id="compare-label-a">A</th><th scope="col" id="compare-label-b">B</th></tr></thead><tbody id="compare-metrics"></tbody></table>
</dialog>
"""

COMPARISON_SCRIPT = r"""
const compare=document.getElementById('model-comparison');
const compareOpen=document.getElementById('compare-open');
const compareSync=document.getElementById('compare-sync');
const compareStatus=document.getElementById('compare-status');
const compareButtons=[...compare.querySelectorAll('[data-compare-view]')];
const compareModels=new Map([...document.querySelectorAll('[data-comparison]')].map(card=>{
  const model=JSON.parse(card.dataset.comparison);
  model.url=card.querySelector('iframe').dataset.src;
  return [model.slug,model];
}));
const sides=['a','b'].map(id=>({select:document.getElementById('compare-'+id),stage:document.getElementById('compare-stage-'+id),label:document.getElementById('compare-label-'+id),api:null,frame:null,base:0,error:false}));
let syncing=false;
const formatter=new Intl.NumberFormat('pt-BR',{maximumFractionDigits:3});
function displayValue(value){
  if(value===null||value===undefined)return '\u2014';
  if(Array.isArray(value))return value.map(v=>formatter.format(v)).join(' \u00d7 ')+' m';
  return typeof value==='number'?formatter.format(value):value;
}
const metrics=[['Dimens\u00f5es X \u00d7 Y \u00d7 Z','bounds_m'],['Malhas (inst\u00e2ncias)','mesh_instances'],['Primitivas','primitives'],['V\u00e9rtices','vertices'],['Tri\u00e2ngulos','triangles'],['Materiais','materials'],['Texturas','textures'],['GLB (bytes)','bytes']];
function compareMetrics(){
  const models=sides.map(side=>compareModels.get(side.select.value));
  sides.forEach((side,i)=>side.label.textContent=models[i].label);
  const body=document.getElementById('compare-metrics');body.replaceChildren();
  function add(label,values){
    const row=document.createElement('tr'),head=document.createElement('th');head.scope='row';head.textContent=label;row.append(head);
    for(const value of values){const cell=document.createElement('td');cell.textContent=displayValue(value);row.append(cell);}
    body.append(row);
  }
  for(const [label,key] of metrics)add(label,models.map(model=>model.statistics[key]));
  add('Materiais (metal / rugosidade)',models.map(model=>model.materials.map(m=>m.name+': '+displayValue(m.metallic)+' / '+displayValue(m.roughness)).join('; ')||'\u2014'));
}
function compareReadiness(){
  const ready=sides.filter(side=>side.api).length;
  const failed=sides.filter(side=>side.error).map(side=>compareModels.get(side.select.value).label);
  compareButtons.forEach(button=>button.disabled=ready!==2);
  compareStatus.textContent=failed.length?'Falha ao carregar: '+failed.join(', '):ready===2?'Modelos prontos para comparar.':ready+' de 2 modelos carregados.';
}
function syncCamera(source){
  if(syncing||!compareSync.checked||!source.api)return;
  const target=sides.find(side=>side!==source);
  if(!target.api||!source.base||!target.base)return;
  syncing=true;
  try{
    const offset=source.api.camera.position.clone().sub(source.api.controls.target).multiplyScalar(target.base/source.base);
    target.api.camera.up.copy(source.api.camera.up);
    target.api.camera.position.copy(target.api.controls.target).add(offset);
    target.api.controls.update();
  }finally{syncing=false;}
}
function loadCompareSide(side){
  if(side.frame)disposeViewer(side.frame);
  side.api=null;side.base=0;side.error=false;
  const model=compareModels.get(side.select.value);
  const frame=document.createElement('iframe');
  const url=new URL(model.url,location.href);url.searchParams.set('compare','1');
  frame.title=model.label;frame.setAttribute('sandbox','allow-scripts allow-same-origin');frame.referrerPolicy='no-referrer';frame.src=url.href;
  side.frame=frame;side.stage.replaceChildren(frame);
  compareReadiness();
}
window.addEventListener('message',event=>{
  if(!compare.open||event.origin!==location.origin||event.data?.type!=='catalog-compare-ready')return;
  const side=sides.find(item=>item.frame&&item.frame.contentWindow===event.source);
  if(!side||side.api)return;
  const api=side.frame.contentWindow.__modelViewerTest;
  if(!api?.camera||!api?.controls){
    side.error=true;compareReadiness();return;
  }
  side.api=api;api.controls.enableDamping=false;
  side.base=api.camera.position.distanceTo(api.controls.target);
  api.controls.addEventListener('change',()=>{if(side.api===api)syncCamera(side);});
  compareReadiness();
  if(sides.every(item=>item.api))syncCamera(sides[0]);
});
for(const side of sides){
  for(const model of compareModels.values()){const option=document.createElement('option');option.value=model.slug;option.textContent=model.label;side.select.append(option);}
  side.select.addEventListener('change',()=>{loadCompareSide(side);compareMetrics();});
}
compareOpen.hidden=compareModels.size<2;
compareOpen.addEventListener('click',()=>{
  const ids=[...compareModels.keys()];
  sides[0].select.value=ids[0];sides[1].select.value=ids[1];
  releaseGallery();compareSync.checked=true;compare.showModal();
  compareMetrics();sides.forEach(loadCompareSide);
});
compareSync.addEventListener('change',()=>syncCamera(sides[0]));
for(const button of compareButtons)button.addEventListener('click',()=>{
  syncing=true;try{for(const side of sides)side.api?.setView(button.dataset.compareView);}finally{syncing=false;}
  syncCamera(sides[0]);
});
document.getElementById('compare-close').addEventListener('click',()=>compare.close());
compare.addEventListener('close',()=>{
  for(const side of sides){if(side.frame)disposeViewer(side.frame);side.api=null;side.frame=null;side.stage.replaceChildren();}
  compareOpen.focus();scheduleGallery();
});
"""


ANIMATION_CONTROLS = """
<div class="clip-controls">
  <div class="clip-buttons">
    <button type="button" data-clip-action="prev" aria-label="Quadro anterior">&#9664;</button>
    <button type="button" data-clip-action="toggle" aria-label="Reproduzir ou pausar">Reproduzir</button>
    <button type="button" data-clip-action="next" aria-label="Pr&#243;ximo quadro">&#9654;</button>
  </div>
  <label class="clip-timeline">Quadro <input type="range" min="0" max="0" value="0" step="1" aria-label="Linha do tempo"></label>
  <output class="clip-frame">0 / 0</output>
  <label>Velocidade <select class="clip-speed"><option value=".25">0,25x</option><option value=".5" selected>0,5x</option><option value="1">1x</option><option value="2">2x</option></select></label>
  <label><input type="checkbox" class="clip-loop"> Repetir</label>
  <small class="clip-info"></small>
</div>
"""

ANIMATION_STYLE = """
<style>
.clip-grid{grid-template-columns:repeat(auto-fit,minmax(min(100%,170px),1fr))}
.clip-controls{display:grid;gap:6px;font-size:.78rem;padding:8px 0}
.clip-buttons{display:grid;grid-template-columns:32px minmax(0,1fr) 32px;gap:4px}
.clip-buttons button{border:1px solid var(--border);background:var(--card);color:var(--foreground);border-radius:4px;padding:5px 3px;font:inherit;cursor:pointer}
.clip-controls button:disabled,.clip-controls input:disabled,.clip-controls select:disabled{opacity:.5;cursor:default}
.clip-controls :focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.clip-controls label{display:flex;align-items:center;gap:5px;flex-wrap:wrap}
.clip-controls select{font:inherit;margin:0;padding:3px}
.clip-timeline input{width:100%;accent-color:var(--accent);margin:0}
.clip-frame{font-variant-numeric:tabular-nums;color:var(--foreground)}
.clip-info{overflow-wrap:anywhere}
</style>
"""

ANIMATION_SCRIPT = r"""
const players=[];
let animationFrame=0,lastAnimationTime=null;
const animationPanel=document.getElementById('panel-personagens');
const numberFormat=new Intl.NumberFormat('pt-BR',{maximumFractionDigits:2});
function renderClip(player){
  const m=player.meta;
  if(!m)return;
  const frame=Math.min(m.frames-1,Math.floor(player.position));
  player.sprite.style.backgroundPosition=(-frame*atlasWidth)+'px '+(-m.row*atlasHeight)+'px';
  player.slider.value=frame;
  player.slider.setAttribute('aria-valuetext',(frame+1)+' / '+m.frames);
  player.counter.textContent=(frame+1)+' / '+m.frames;
  player.toggle.textContent=player.playing?'Pausar':'Reproduzir';
  player.info.textContent=numberFormat.format(m.fps*player.speed)+' fps / atlas: '+m.fps+' fps / '+numberFormat.format(m.frames/m.fps)+' s';
}
function validClip(m){
  return m&&Number.isInteger(m.row)&&m.row>=0&&Number.isInteger(m.frames)&&m.frames>0&&Number.isFinite(m.fps)&&m.fps>0;
}
function loadClip(player,direction){
  const m=clips[player.sprite.dataset.action+'_'+direction];
  player.meta=validClip(m)?m:null;
  player.position=0;
  player.playing=!!player.meta;
  player.loop.checked=!!player.meta?.loop;
  player.controls.querySelectorAll('button,input,select').forEach(el=>el.disabled=!player.meta);
  player.sprite.style.animation='none';
  if(!player.meta){
    player.sprite.style.visibility='hidden';
    player.counter.textContent='0 / 0';
    player.toggle.textContent='Reproduzir';
    player.info.textContent='Metadados indispon\u00edveis';
    return;
  }
  player.sprite.style.visibility='';
  player.slider.max=m.frames-1;
  renderClip(player);
}
function activePlayers(){
  return document.hidden||animationPanel.hidden?[]:players.filter(p=>p.playing&&!p.block.hidden&&p.meta);
}
function scheduleAnimations(){
  if(!animationFrame&&activePlayers().length){
    lastAnimationTime=null;
    animationFrame=requestAnimationFrame(tickAnimations);
  }
}
function tickAnimations(now){
  animationFrame=0;
  const dt=lastAnimationTime===null?0:Math.max(0,now-lastAnimationTime)/1000;
  lastAnimationTime=now;
  for(const p of activePlayers()){
    const m=p.meta;
    p.position+=dt*m.fps*p.speed;
    if(p.position>=m.frames){
      if(p.loop.checked)p.position%=m.frames;
      else{p.position=m.frames-1;p.playing=false;}
    }
    renderClip(p);
  }
  if(activePlayers().length)animationFrame=requestAnimationFrame(tickAnimations);
  else lastAnimationTime=null;
}
for(const block of document.querySelectorAll('.actor-block')){
  const direction=block.querySelector('.direction');
  const local=[];
  for(const figure of block.querySelectorAll('.clip')){
    const controls=figure.querySelector('.clip-controls');
    const player={block,controls,sprite:figure.querySelector('.sprite'),slider:controls.querySelector('input[type=range]'),counter:controls.querySelector('.clip-frame'),toggle:controls.querySelector('[data-clip-action=toggle]'),speedSelect:controls.querySelector('.clip-speed'),loop:controls.querySelector('.clip-loop'),info:controls.querySelector('.clip-info'),position:0,speed:1/previewSlowdown,playing:false,meta:null};
    local.push(player);players.push(player);
    loadClip(player,direction.value);
    player.toggle.addEventListener('click',()=>{
      if(!player.meta)return;
      if(!player.playing&&!player.loop.checked&&player.position>=player.meta.frames-1)player.position=0;
      player.playing=!player.playing;renderClip(player);scheduleAnimations();
    });
    function seek(value){
      if(!player.meta)return;
      player.playing=false;
      player.position=Math.min(player.meta.frames-1,Math.max(0,value));
      renderClip(player);
    }
    player.slider.addEventListener('input',()=>seek(Number(player.slider.value)));
    controls.querySelector('[data-clip-action=prev]').addEventListener('click',()=>seek(Math.floor(player.position)-1));
    controls.querySelector('[data-clip-action=next]').addEventListener('click',()=>seek(Math.floor(player.position)+1));
    player.speedSelect.addEventListener('change',()=>{player.speed=Number(player.speedSelect.value);renderClip(player);});
  }
  direction.addEventListener('change',()=>{for(const player of local)loadClip(player,direction.value);scheduleAnimations();});
}
const animationVisibility=new MutationObserver(()=>{
  if(!activePlayers().length&&animationFrame){cancelAnimationFrame(animationFrame);animationFrame=0;lastAnimationTime=null;}
  scheduleAnimations();
});
animationVisibility.observe(animationPanel,{attributes:true,attributeFilter:['hidden']});
for(const block of document.querySelectorAll('.actor-block'))animationVisibility.observe(block,{attributes:true,attributeFilter:['hidden']});
document.addEventListener('visibilitychange',()=>{
  if(document.hidden&&animationFrame){cancelAnimationFrame(animationFrame);animationFrame=0;lastAnimationTime=null;}
  scheduleAnimations();
});
scheduleAnimations();
"""


GALLERY_STYLE = """
<style>
.interactive-viewer[hidden],.gallery-placeholder[hidden]{display:none!important}
.gallery-placeholder{padding:12px;text-align:center;color:#526057;font-size:.85rem;background:#f5f7f6;width:100%;height:100%;display:grid;place-items:center}
</style>
"""

GALLERY_SCRIPT = r"""
// Bound concurrent gallery contexts. Modal views have their own exclusive budget.
const galleryLimit=4;
const galleryCards=[...document.querySelectorAll('[data-comparison]')].map(card=>({
  card,stage:card.querySelector('.model-stage'),frame:card.querySelector('iframe'),
  placeholder:card.querySelector('.gallery-placeholder')
}));
let galleryRequest=0;
function disposeViewer(frame){
  try{
    const api=frame.contentWindow.__modelViewerTest;
    if(api?.renderer){
      api.controls?.dispose();
      api.renderer.dispose();
      api.renderer.forceContextLoss();
    }
  }catch(error){/* An incomplete or detached frame needs no explicit cleanup. */}
}
function unloadGalleryItem(item){
  if(!item.frame.hasAttribute('src'))return;
  disposeViewer(item.frame);
  item.frame.removeAttribute('src');
  item.frame.hidden=true;item.placeholder.hidden=false;
}
function releaseGallery(){
  if(galleryRequest){cancelAnimationFrame(galleryRequest);galleryRequest=0;}
  galleryCards.forEach(unloadGalleryItem);
}
function refreshGallery(){
  galleryRequest=0;
  if(document.hidden||inspector.open||compare.open||document.getElementById('panel-modelos').hidden){
    releaseGallery();return;
  }
  const candidates=[];
  for(const item of galleryCards){
    if(item.card.hidden)continue;
    const r=item.stage.getBoundingClientRect();
    const width=Math.max(0,Math.min(r.right,innerWidth)-Math.max(r.left,0));
    const height=Math.max(0,Math.min(r.bottom,innerHeight)-Math.max(r.top,0));
    if(width*height>0)candidates.push({item,area:width*height,distance:Math.abs((r.top+r.bottom)/2-innerHeight/2),active:item.frame.hasAttribute('src')});
  }
  candidates.sort((a,b)=>b.area-a.area||a.distance-b.distance||Number(b.active)-Number(a.active));
  const chosen=new Set(candidates.slice(0,galleryLimit).map(entry=>entry.item));
  for(const item of galleryCards)if(!chosen.has(item))unloadGalleryItem(item);
  for(const item of chosen){
    if(!item.frame.hasAttribute('src')){
      item.frame.src=item.frame.dataset.src;
      item.frame.hidden=false;item.placeholder.hidden=true;
    }
  }
}
function scheduleGallery(){
  if(!galleryRequest)galleryRequest=requestAnimationFrame(refreshGallery);
}
if(galleryCards.length){
  const galleryObserver=new MutationObserver(scheduleGallery);
  galleryObserver.observe(document.getElementById('panel-modelos'),{attributes:true,subtree:true,attributeFilter:['hidden']});
  const galleryResize=new ResizeObserver(scheduleGallery);
  galleryResize.observe(document.body);
  window.addEventListener('scroll',scheduleGallery,{passive:true,capture:true});
  window.addEventListener('resize',scheduleGallery,{passive:true});
  document.addEventListener('visibilitychange',()=>document.hidden?releaseGallery():scheduleGallery());
  window.addEventListener('pagehide',releaseGallery);
  window.addEventListener('pageshow',scheduleGallery);
  scheduleGallery();
}
"""


REFERENCE_STYLE = """
<style>
.reference-layout{display:grid;grid-template-columns:minmax(0,1fr);gap:12px}
.reference-layout.with-reference{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}
#godot-reference[hidden]{display:none!important}
#godot-reference{min-width:0;border:1px solid var(--border);padding:10px}
#godot-reference h3{margin:0 0 8px;font-size:1rem}
#godot-reference select{max-width:100%;margin-bottom:8px}
#godot-reference-image{display:grid;place-items:center;background:#f2f4f5;min-height:120px}
#godot-reference-image img{display:block;width:100%;max-height:48vh;object-fit:contain}
#godot-reference-toggle{margin-bottom:8px}
@media(max-width:740px){.reference-layout.with-reference{grid-template-columns:1fr}}
</style>
"""

REFERENCE_SCRIPT = r"""
const referenceToggle=document.getElementById('godot-reference-toggle');
const referencePanel=document.getElementById('godot-reference');
const referenceSelect=document.getElementById('godot-reference-select');
const referenceImage=document.getElementById('godot-reference-image');
const referenceNote=document.getElementById('godot-reference-note');
const referenceAvailability=document.getElementById('godot-reference-availability');
const referenceLayout=referencePanel.closest('.reference-layout');
let currentReferences=[];
function resetGodotReference(){
  currentReferences=[];referenceSelect.replaceChildren();referenceImage.replaceChildren();
  referencePanel.hidden=true;referenceToggle.hidden=true;referenceToggle.setAttribute('aria-expanded','false');
  referenceLayout.classList.remove('with-reference');referenceAvailability.textContent='';
}
function prepareGodotReference(card){
  resetGodotReference();
  currentReferences=JSON.parse(card.dataset.comparison).references||[];
  referenceToggle.hidden=!currentReferences.length;
  if(!currentReferences.length){
    referenceAvailability.textContent='Sem captura Godot associada a este modelo nesta gera\u00e7\u00e3o.';
    return;
  }
  currentReferences.forEach((ref,index)=>{
    const option=document.createElement('option');option.value=String(index);option.textContent=ref.label;referenceSelect.append(option);
  });
  referenceAvailability.textContent=currentReferences.length+' captura(s) Godot dispon\u00edvel(is) nesta gera\u00e7\u00e3o.';
}
function showGodotReference(){
  if(referencePanel.hidden)return;
  const ref=currentReferences[Number(referenceSelect.value)];
  if(!ref)return;
  const img=document.createElement('img');img.alt=ref.label;
  img.addEventListener('error',()=>{if(img.isConnected)referenceNote.textContent='Captura indispon\u00edvel.';});
  img.src=ref.url;referenceImage.replaceChildren(img);
  referenceNote.textContent=ref.kind==='turntable'?
    'Mesmo tipo de objeto, captura ortogr\u00e1fica com luz de est\u00fadio Godot; c\u00e2mera, escala e luz n\u00e3o equivalentes ao navegador. Compare qualitativamente.':
    'Refer\u00eancia contextual da cena no Godot; n\u00e3o \u00e9 uma captura isolada do GLB. C\u00e2mera, ambiente e luz diferentes.';
}
referenceToggle.addEventListener('click',()=>{
  referencePanel.hidden=!referencePanel.hidden;
  referenceToggle.setAttribute('aria-expanded',String(!referencePanel.hidden));
  referenceLayout.classList.toggle('with-reference',!referencePanel.hidden);
  if(referencePanel.hidden)referenceImage.replaceChildren();else showGodotReference();
});
referenceSelect.addEventListener('change',showGodotReference);
"""


def make_page(state: PreviewState, lightweight: bool = True) -> str:
    ASSETS = state.project_root / "assets"
    image_inventory = classify_images(state.project_root)
    grouped = {category: [item for item in image_inventory if item['category'] == category]
               for category in ('personagens', 'texturas', 'assets', 'imagens')}
    def image_tile(item):
        source, category = item['source'], item['category']
        name = Path(source).stem.replace('_', ' ')
        return (f'<figure class="tile {"material" if category == "texturas" else ""}" data-search="{html.escape(name + ' ' + source)}">'
                f'<img data-source="{html.escape(source)}" data-category="{category}" '
                f'src="/asset/{quote(source.removeprefix("assets/"))}?v={version}" '
                f'alt="{html.escape(name)}"><figcaption>{html.escape(name)}</figcaption></figure>')
    try:
        animation_data = json.loads((ASSETS / "actors" / "animations.json").read_text(encoding="utf-8"))
        animations = animation_data["animations"]
        frame_w, frame_h = animation_data["size"]
    except (OSError, ValueError, KeyError) as exc:
        animations, frame_w, frame_h = {}, 40, 48
        animation_error = str(exc)
    else:
        animation_error = ""

    version = html.escape(state.status()["version"])
    scene = (
        f'<img class="scene" data-source="capture/0" data-category="cena" src="/scene.png?v={version}" alt="Captura de runtime da cena 3D">'
        if state.scene_image.is_file()
        else '<div class="missing">Aguardando a primeira captura 3D…</div>'
    )
    model_cards = "".join(
        f'<figure class="model-card"><div class="model-stage"><img src="/model/{slug}.webp?v={version}" '
        f'alt="Modelo 3D: {html.escape(label)}" loading="lazy"></div><figcaption>{html.escape(label)}'
        f'<small>Modelo do runtime · giro 360°</small></figcaption></figure>'
        if (state.model_images / f"{slug}.webp").is_file()
        else f'<figure class="model-card"><div class="model-stage missing">Aguardando captura…</div>'
        f'<figcaption>{html.escape(label)}</figcaption></figure>'
        for slug, label in MODEL_PREVIEWS.items()
    )
    actors_html: list[str] = []
    for actor, label in (("survivor", "Sobrevivente"), ("infected", "Infectado")):
        atlas_rel = f"actors/{actor}_atlas.png"
        if not any(item['source'] == 'assets/' + atlas_rel for item in grouped['personagens']):
            continue
        atlas_url = f"/asset/{atlas_rel}?v={version}"
        clips_html: list[str] = []
        for action, action_label in (("idle", "Parado"), ("walk", "Caminhada"), ("attack", "Ataque"), ("hurt", "Ferido")):
            clip = animations.get(f"{action}_south", {"row": 0, "frames": 1, "fps": 1})
            if (not isinstance(clip,dict) or type(clip.get("row")) is not int or clip["row"]<0
                    or type(clip.get("frames")) is not int or clip["frames"]<1
                    or not isinstance(clip.get("fps"),(int,float)) or not 0<clip["fps"]<float("inf")):
                clip = {"row":0,"frames":1,"fps":1}
            row, frames, fps = clip["row"], clip["frames"], clip["fps"]
            # steps(n,end) samples 0..n-1; the endpoint is one cell beyond
            # the final frame, otherwise each step splits neighbouring poses.
            end_x = -(frames * frame_w)
            clips_html.append(
                f'<figure class="clip"><div class="stage"><div class="sprite" '
                f'data-action="{action}" style="--sheet:url(\'{atlas_url}\');--y:{-row * frame_h}px;'
                f'--end:{end_x}px;--steps:{frames};--duration:{1000 * frames / fps * PREVIEW_SLOWDOWN:.3f}ms"></div></div>'
                f'<figcaption><strong>{action_label}</strong><small>{frames} quadros · {fps / PREVIEW_SLOWDOWN:g} fps na prévia inicial · atlas: {fps} fps</small>{ANIMATION_CONTROLS}</figcaption></figure>'
            )
        actors_html.append(
            f'<section class="actor-block" data-search="{html.escape(label + ' assets/' + atlas_rel + ' parado caminhada ataque ferido idle walk attack hurt')}"><div class="section-head"><h3>{label}</h3>'
            f'<label>Direção <select class="direction"><option value="south">Sul</option>'
            f'<option value="east">Leste</option><option value="north">Norte</option>'
            f'<option value="west">Oeste</option></select></label></div>'
            f'<div class="actor-layout"><figure class="atlas"><img data-source="assets/{atlas_rel}" data-category="personagens" src="{atlas_url}" alt="Atlas do {label.lower()}">'
            f'<figcaption>Atlas completo · 4 direções</figcaption></figure>'
            f'<div class="clip-grid">{"".join(clips_html)}</div></div></section>'
        )

    actor_props_html = ''.join(image_tile(item) for item in grouped['personagens']
                               if item['source'] not in {'assets/actors/survivor_atlas.png', 'assets/actors/infected_atlas.png'})
    labels = {'texturas': 'Texturas', 'assets': 'Assets 2D', 'imagens': 'Imagens'}
    category_tabs = ''.join(f'<button type="button" role="tab" id="tab-{category}" aria-controls="panel-{category}" aria-selected="false" data-tab="{category}">{label}</button>'
                            for category, label in labels.items() if grouped[category])
    category_panels = ''.join(f'<section class="catalog-panel" id="panel-{category}" role="tabpanel" aria-labelledby="tab-{category}" data-tab-panel="{category}" hidden><h2>{label}</h2><div class="tiles">{"".join(image_tile(item) for item in grouped[category])}</div></section>'
                              for category, label in labels.items() if grouped[category])
    error_html = f'<p class="warning">Metadados de animação indisponíveis: {html.escape(animation_error)}</p>' if animation_error else ""
    animation_json = json.dumps(animations, ensure_ascii=False, separators=(",", ":")).replace("<","\\u003c")
    try:
        viewer_template = "" if lightweight else state.interactive_viewer.read_text(encoding="utf-8")
        models_match = True if lightweight else re.search(
            r'(<script id="viewer-models" type="application/json">)(.*?)(</script>)',
            viewer_template,
            re.DOTALL,
        )
        if models_match is None:
            raise ValueError("JSON dos modelos não encontrado no visualizador")
        # The template supplies renderer code ONLY. Never use its baked models.
        with state.lock:
            viewer_models = dict(state.viewer_models)
        if set(viewer_models) != expected_model_ids(state.project_root):
            raise ValueError("Inventário de modelos incompleto antes de gerar HTML")
        model_labels = {slug: entry["label"] for slug, entry in viewer_models.items()}
        viewer_template = viewer_template.replace("#e9eade", "#ffffff")
        # A ground plane must not hide the entire model after an orbit under it.
        viewer_template = viewer_template.replace("controls.maxPolarAngle=Math.PI-.035", "controls.maxPolarAngle=Math.PI/2-.035")
        viewer_template = viewer_template.replace("controls.minDistance=Math.max(fitDistance*.18,.12)", "controls.minDistance=Math.max(radius*1.05,fitDistance*.18,.12)")
        viewer_template = viewer_template.replace(
            "button.textContent=data.label;",
            "button.textContent=({sedan:'Sedã',tree:'Árvore','water-bottle':'Garrafa','supply-can':'Lata'})[slug]||data.label;",
        )
        viewer_template = viewer_template.replace(
            "</head>",
            """<style>
html,body{width:100%;height:100%;min-height:0;margin:0;overflow:hidden;background:#fff!important;color:#26362e}
main{position:relative;width:100%;height:100%;min-height:0;padding:0;margin:0}
.kicker,#model-title,.intro,.caption,.hint,.model-tabs{display:none!important}
.viewer{position:absolute;inset:0;width:100%;height:100%;min-height:0;aspect-ratio:1/1;border:0;background:#fff}
.viewer canvas{background:#fff}
.views{display:none!important}
.views button{padding:4px 5px;font-size:9px;background:#ffffffed;border-color:#111;color:#26362e}
.views button[aria-pressed="true"]{background:#315b49;border-color:#315b49;color:#fff}
.status{color:#68736a}
</style></head>""",
        )
        model_cards = "".join(
            _interactive_model_card(viewer_template, slug, label, viewer_models[slug])
            for slug, label in model_labels.items()
            if slug in viewer_models
        )
        viewer_error = "" if all(slug in viewer_models for slug in model_labels) else (
            '<p class="warning">Um ou mais modelos não têm dados no visualizador interativo.</p>'
        )
    except (OSError, ValueError, KeyError) as exc:
        raise ValueError(f"Visualizador 3D interativo indisponível: {exc}") from exc

    campaign_scenes = "".join(
        f'<figure data-search="{html.escape(label + ' ' + filename)}"><img class="scene" data-source="capture/{index}" data-category="cena" src="/campaign-scene/{filename}?v={version}" alt="{label}"><figcaption>{label} · captura real Godot, câmera de inspeção e posição controladas; não é travessia completa.</figcaption></figure>'
        for index, (filename, label) in enumerate((("campaign-hospital-exterior.png", "Hospital Santa Luz — exterior"), ("campaign-hospital-corridor.png", "Hospital Santa Luz — corredor térreo")), 1)
        if (state.model_frames / filename).is_file()
    )
    residential_scene = ""
    if (state.project_root / 'cenas/prototipos/residential_quality.tscn').is_file():
        residential_scene = (f'<figure data-search="Cena residencial residential-quality"><img class="scene" data-source="capture/3" data-category="cena" '
            f'src="/campaign-scene/residential-quality.png?v={version}" alt="Cena residencial — captura real Godot">'
            '<figcaption>Cena residencial · captura real Godot da cena residential_quality.tscn; '
            'câmera e luz diurna originais, GI estabilizada; instruções de inspeção ocultas.</figcaption></figure>')
    residential_note = (' Casa residencial detalhada: materiais PBR aproximados sem triplanar; '
        'o navegador não reproduz a iluminação do jogo. Veja a captura real na aba Cena.'
        if 'residential-house' in viewer_models else '')
    # Source-version polling belongs only to the retired live viewer. The
    # window-scoped production server serves immutable on-open generations.
    polling_script = "" if lightweight else """async function poll(){try{const r=await fetch('/api/version?ts='+Date.now(),{cache:'no-store'});const data=await r.json();document.getElementById('capture-status').textContent=data.capture;if(previous&&data.version!==previous&&!busy){busy=true;location.reload();return}previous=data.version}catch(e){document.getElementById('capture-status').textContent='Servidor indisponível'}setTimeout(poll,1000)}
window.addEventListener('load',()=>{poll()});"""
    mode_label = "CATÁLOGO LOCAL · atualizado ao abrir" if lightweight else "PRÉVIA AO VIVO · atualização automática"
    return f'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Prévia visual dos assets</title><link rel="icon" href="data:,">
<style>
body{{--foreground:#eaf2ff;--muted-foreground:#aec2d9;--accent:#82c5ff;--border:#31506e;--card:#102844;margin:0;color:var(--foreground);font-family:inherit;background:#07182b;line-height:1.45;min-height:100vh}}main{{padding:14px 16px 26px;max-width:1180px}}h1{{font-size:1.55rem;margin:0 0 5px}}h2{{font-size:1.2rem;margin:26px 0 10px;border-bottom:1px solid var(--border);padding-bottom:6px}}h3{{font-size:1.05rem;margin:0}}p,.muted,small{{color:var(--muted-foreground)}}.sub{{margin:0 0 14px}}.live{{display:inline-block;color:var(--accent);font-size:.8rem;margin-bottom:7px}}.scene{{display:block;width:min(960px,100%);height:auto;border:1px solid var(--border)}}.caption,.note{{font-size:.84rem;margin-top:7px;max-width:90ch}}.actor-block{{margin:14px 0 20px;padding:14px;border:1px solid var(--border);background:var(--card);max-width:1120px}}.section-head{{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}}select{{margin-left:5px;padding:6px 8px;color:var(--foreground);background:var(--card);border:1px solid var(--border);border-radius:5px}}.actor-layout{{display:grid;grid-template-columns:minmax(145px,205px) 1fr;gap:12px;margin-top:12px;align-items:start}}.atlas{{margin:0;padding:8px;border:1px solid var(--border);text-align:center}}.atlas img{{display:block;max-height:370px;max-width:100%;width:auto;height:auto;image-rendering:pixelated;margin:0 auto 6px}}.atlas figcaption,.tile figcaption{{font-size:.8rem;color:var(--muted-foreground);overflow-wrap:anywhere}}.clip-grid{{display:grid;grid-template-columns:repeat(4,minmax(100px,1fr));gap:8px}}.clip{{margin:0;min-width:0;padding:6px}}.stage{{height:auto;aspect-ratio:1/1;display:grid;place-items:center;overflow:hidden;background:repeating-conic-gradient(color-mix(in srgb,var(--card) 65%,transparent) 0% 25%,transparent 0% 50%) 50%/16px 16px}}.sprite{{width:{frame_w}px;height:{frame_h}px;background-image:var(--sheet);background-repeat:no-repeat;background-position:0 var(--y);image-rendering:pixelated;transform:scale(2);animation:play var(--duration) steps(var(--steps),end) infinite}}@keyframes play{{to{{background-position:var(--end) var(--y)}}}}.clip figcaption{{margin-top:7px;font-size:.88rem;display:flex;flex-direction:column;gap:2px}}.tiles{{display:grid;grid-template-columns:repeat(auto-fill,minmax(130px,1fr));gap:8px;max-width:1120px}}.tile{{min-width:0;margin:0;padding:0;background:transparent}}.tile img{{display:block;width:100%;height:auto;aspect-ratio:1/1;box-sizing:border-box;object-fit:contain;padding:8px;border:3px solid #111;outline:none;filter:none}}.material img{{height:auto;image-rendering:auto}}.warning,.missing{{padding:18px;border:1px solid var(--border);color:var(--muted-foreground);max-width:900px}}code{{color:var(--accent)}}@media(max-width:700px){{.actor-layout{{grid-template-columns:1fr}}.atlas img{{max-height:270px}}.clip-grid{{grid-template-columns:repeat(2,minmax(100px,1fr))}}}}
 </style><style>.tile{{border:0;padding:0;background:transparent}}.tile img{{width:100%;height:auto;aspect-ratio:1/1;box-sizing:border-box;object-fit:contain;padding:8px;border:3px solid #111;outline:none;filter:none;background:#fff}}.material img{{height:auto;image-rendering:auto}}.atlas{{border:0;padding:0}}.atlas img{{width:100%;height:auto;max-height:none;aspect-ratio:1/1;box-sizing:border-box;object-fit:contain;padding:8px;border:3px solid #111;filter:none;background:#fff}}.clip{{border:0;padding:0}}.stage{{width:100%;height:auto;aspect-ratio:1/1;box-sizing:border-box;border:3px solid #111;background:#fff}}.sprite{{filter:none}}.scene{{outline:1px solid var(--border);outline-offset:1px}}.model-grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:12px;max-width:1000px}}.interactive-viewer{{display:block;width:100%;height:100%;border:0;background:#fff}}.model-card{{margin:0;min-width:0}}.model-stage{{width:100%;aspect-ratio:1/1;box-sizing:border-box;overflow:hidden;border:3px solid #111;background:#fff;display:grid;place-items:center}}.model-card figcaption{{padding-top:5px;font-size:.9rem;color:var(--foreground)}}.catalog-tabs{{display:flex;flex-wrap:wrap;gap:7px;margin:14px 0 18px}}.catalog-tabs button{{padding:7px 12px;border:1px solid var(--border);border-radius:5px;background:var(--card);color:var(--foreground);font:inherit;cursor:pointer}}.catalog-tabs button[aria-selected="true"]{{background:var(--accent);color:#07182b;border-color:var(--accent)}}.catalog-panel[hidden]{{display:none!important}}.catalog-panel>h2:first-child{{margin-top:0}}@media(max-width:700px){{.model-grid{{grid-template-columns:repeat(auto-fill,minmax(160px,1fr))}}}}.catalog-search{{max-width:700px;margin:16px 0 8px}}.catalog-search label{{display:block;font-weight:600;margin-bottom:5px}}.search-controls{{display:flex;gap:8px}}.search-controls input{{flex:1;min-width:0;background:var(--card);color:var(--foreground);border:1px solid var(--border);border-radius:5px;padding:9px 12px;font:inherit}}.search-controls button{{background:var(--card);color:var(--foreground);border:1px solid var(--border);border-radius:5px;padding:8px 12px;font:inherit;cursor:pointer}}.catalog-search :focus-visible,.catalog-tabs :focus-visible{{outline:2px solid var(--accent);outline-offset:2px}}#catalog-search-status{{font-size:.85rem;margin:6px 0}}[data-search][hidden]{{display:none!important}}.tab-count{{font-size:.8em;margin-left:.45em}}.search-empty{{padding:12px 0;color:var(--muted-foreground)}}.inspect-model,.inspector-close{{background:var(--card);color:var(--foreground);border:1px solid var(--border);border-radius:5px;padding:7px 12px;font:inherit;cursor:pointer}}.inspect-model{{display:block;margin-top:6px;width:100%}}.inspect-model:hover,.inspector-close:hover{{border-color:var(--accent)}}.inspect-model:focus-visible,.inspector-close:focus-visible{{outline:2px solid var(--accent);outline-offset:2px}}#model-inspector{{width:min(1040px,94vw);max-width:94vw;max-height:94vh;padding:16px;border:1px solid var(--border);border-radius:8px;color:var(--foreground);background:var(--card);overflow:auto}}#model-inspector::backdrop{{background:rgba(0,0,0,.72)}}.inspector-header{{display:flex;align-items:center;justify-content:space-between;gap:12px}}.inspector-header h2{{margin:0;padding:0;border:0;overflow-wrap:anywhere}}.inspector-stage{{height:min(65vh,680px);min-height:180px;background:#fff;border:1px solid var(--border)}}.inspector-stage iframe{{display:block;width:100%;height:100%;border:0}}#model-inspector p{{margin:8px 0;font-size:.85rem}} </style></head><body><main>
<span class="live">● {mode_label}</span><h1>Catálogo de assets</h1><p class="sub">Estado: <span id="capture-status">{html.escape(state.status()["capture"])}</span></p>
<div class="catalog-search">
<label for="catalog-search">Buscar assets</label>
<div class="search-controls"><input id="catalog-search" type="search" placeholder="Nome, ID ou caminho do Godot ou Windows" autocomplete="off"><button type="button" id="catalog-clear">Limpar</button></div>
<p id="catalog-search-status" role="status" aria-live="polite"></p>
</div>
<nav class="catalog-tabs" role="tablist" aria-label="Categorias do catálogo">
<button type="button" role="tab" id="tab-modelos" aria-controls="panel-modelos" aria-selected="true" data-tab="modelos">Modelos 3D</button>
<button type="button" role="tab" id="tab-cena" aria-controls="panel-cena" aria-selected="false" data-tab="cena">Cena</button>
<button type="button" role="tab" id="tab-personagens" aria-controls="panel-personagens" aria-selected="false" data-tab="personagens">Personagens</button>
{category_tabs}
</nav>
<section class="catalog-panel" id="panel-modelos" role="tabpanel" aria-labelledby="tab-modelos" data-tab-panel="modelos"><h2>Modelos 3D</h2>{viewer_error}<button type="button" id="compare-open" class="compare-button" hidden>Comparar modelos 3D</button><p class="note">Edifícios da campanha: malhas procedurais reais, materiais PBR aproximados sem triplanar Godot. Modelos anteriores preservados.{residential_note}</p><div class="model-grid">{model_cards}</div></section>
<section class="catalog-panel" id="panel-cena" role="tabpanel" aria-labelledby="tab-cena" data-tab-panel="cena" hidden><h2>Cena completa em jogo</h2><div {'data-search="Cena principal runtime scene"' if state.scene_image.is_file() else ''}>{scene}<p class="caption">Captura do runtime da cena principal configurada.</p></div>{campaign_scenes}{residential_scene}</section>
<section class="catalog-panel" id="panel-personagens" role="tabpanel" aria-labelledby="tab-personagens" data-tab-panel="personagens" hidden><h2>Personagens e animações</h2>{error_html}<p class="note">Animações derivadas dos atlases; velocidade inicial de 50%; pausa, quadro a quadro e repetição ajustáveis.</p>{''.join(actors_html)}<h2>Arte e props de personagem</h2><div class="tiles">{actor_props_html}</div></section>
{category_panels}
<dialog id="model-inspector" aria-labelledby="inspector-title">
<div class="inspector-header"><h2 id="inspector-title">Modelo 3D</h2><button type="button" class="inspector-close" autofocus>Fechar</button></div>
<p>Arraste para girar, use a roda do mouse para aproximar e os controles para mudar o ponto de vista.</p>
<button type="button" id="godot-reference-toggle" class="compare-button" aria-expanded="false" aria-controls="godot-reference" hidden>Refer&#234;ncia Godot</button>
<div class="reference-layout"><div class="inspector-stage"></div>
<section id="godot-reference" hidden aria-label="Captura de refer&#234;ncia Godot">
<h3>Godot &#8212; captura original</h3>
<label>Captura <select id="godot-reference-select"></select></label>
<div id="godot-reference-image"></div><p id="godot-reference-note"></p>
</section></div>
<p id="godot-reference-availability" role="status"></p>
<p>Visualização no navegador; a iluminação do jogo pode ser diferente.</p>
</dialog>
{COMPARISON_MARKUP}
{ANIMATION_STYLE}
{GALLERY_STYLE}
{REFERENCE_STYLE}
</main><script>
const clips={animation_json};let previous="";let busy=false;
const search=document.getElementById('catalog-search');
const clearSearch=document.getElementById('catalog-clear');
const searchStatus=document.getElementById('catalog-search-status');
const tabs=[...document.querySelectorAll('.catalog-tabs [role="tab"]')];
const panels=[...document.querySelectorAll('.catalog-panel')];
function normalizeSearch(value){{return value.normalize('NFD').replace(/[\\u0300-\\u036f]/g,'').toLowerCase().replace(/[_./-]+/g,' ').trim();}}
const groups=panels.map(panel=>{{
  const tab=tabs.find(item=>item.dataset.tab===panel.dataset.tabPanel);
  const count=document.createElement('span');count.className='tab-count';tab.append(count);
  const empty=document.createElement('p');empty.className='search-empty';empty.textContent='Nenhum asset nesta categoria para a busca atual.';panel.append(empty);
  const items=[...panel.querySelectorAll('[data-search]')].map(item=>({{item,key:normalizeSearch(item.dataset.search+' '+tab.textContent)}}));
  return {{panel,tab,count,empty,items}};
}});
function filterCatalog(){{
  const query=search.value.trim().replace(/^"(.*)"$/, '$1').replaceAll('\\\\','/')
    .replace(/^res:\\/\\//i,'').replace(/^(?:[a-z]:|\\/)\\/.*?\\/(?=assets\\/)/i,'');
  const terms=normalizeSearch(query).split(/\\s+/).filter(Boolean);
  let total=0,available=0,active=0;
  for(const group of groups){{
    let visible=0;
    for(const entry of group.items){{
      const match=terms.every(term=>entry.key.includes(term));
      entry.item.hidden=!match;
      if(match)visible++;
    }}
    total+=visible;available+=group.items.length;
    group.count.textContent='('+visible+')';
    group.empty.hidden=!terms.length||visible>0;
    if(!group.panel.hidden)active=visible;
  }}
  clearSearch.disabled=!search.value;
  searchStatus.textContent=terms.length?total+' de '+available+' assets encontrados · '+active+' nesta categoria':available+' assets no catálogo · '+active+' nesta categoria';
}}
for(const tab of tabs)tab.addEventListener('click',()=>{{
  for(const button of tabs)button.setAttribute('aria-selected',String(button===tab));
  for(const panel of panels)panel.hidden=panel.dataset.tabPanel!==tab.dataset.tab;
  filterCatalog();
}});
search.addEventListener('input',filterCatalog);
clearSearch.addEventListener('click',()=>{{search.value='';filterCatalog();search.focus();}});
filterCatalog();
const inspector=document.getElementById('model-inspector');
const inspectorStage=inspector.querySelector('.inspector-stage');
const inspectorClose=inspector.querySelector('.inspector-close');
let inspectorTrigger=null;
document.querySelectorAll('.inspect-model').forEach(button=>button.addEventListener('click',()=>{{
  const preview=button.closest('.model-card').querySelector('iframe');
  const url=new URL(preview.dataset.src,location.href);
  url.searchParams.set('inspect','1');
  const frame=document.createElement('iframe');
  frame.title=preview.title;
  frame.setAttribute('sandbox','allow-scripts allow-same-origin');
  frame.referrerPolicy='no-referrer';
  frame.src=url.href;
  inspectorTrigger=button;
  document.getElementById('inspector-title').textContent=button.getAttribute('aria-label').replace('Inspecionar ','');
  releaseGallery();
  inspectorStage.replaceChildren(frame);
  prepareGodotReference(button.closest(".model-card"));
  inspector.showModal();
}}));
inspectorClose.addEventListener('click',()=>inspector.close());
inspector.addEventListener('close',()=>{{
  resetGodotReference();
  inspectorStage.querySelectorAll('iframe').forEach(disposeViewer);
  inspectorStage.replaceChildren();
  if(inspectorTrigger)inspectorTrigger.focus();
  inspectorTrigger=null;
  scheduleGallery();
}});
{COMPARISON_SCRIPT}
{REFERENCE_SCRIPT}
const atlasWidth={frame_w},atlasHeight={frame_h},previewSlowdown={PREVIEW_SLOWDOWN};
{ANIMATION_SCRIPT}
{GALLERY_SCRIPT}
window.addEventListener('message',event=>{{if(event.source!==parent||event.data?.type!=='asset-preview-theme')return;const vars=event.data.variables||{{}};for(const name of ['foreground','muted-foreground','accent','border','card'])document.documentElement.style.setProperty('--'+name,vars[name]||'')}});
{polling_script}
function reportHeight(){{parent.postMessage({{type:'asset-preview-height',height:document.documentElement.scrollHeight}},'*')}};window.addEventListener('load',reportHeight);new ResizeObserver(reportHeight).observe(document.body);
</script></body></html>'''


def make_light_page(state: PreviewState) -> str:
    return make_page(state, lightweight=True)


class PreviewHandler(BaseHTTPRequestHandler):
    state: PreviewState

    def log_message(self, _format: str, *_args: object) -> None:
        return

    def _send(self, body: bytes, content_type: str, status: int = 200) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        path = unquote(urlsplit(self.path).path)
        if path == "/":
            self._send(make_page(self.state).encode("utf-8"), "text/html; charset=utf-8")
            return
        if path == "/api/version":
            body = json.dumps(self.state.status(), ensure_ascii=False).encode("utf-8")
            self._send(body, "application/json; charset=utf-8")
            return
        if path == "/scene.png":
            if self.state.scene_image.is_file():
                self._send(self.state.scene_image.read_bytes(), "image/png")
            else:
                self._send(b"3D capture not ready", "text/plain; charset=utf-8", 404)
            return
        if path.startswith("/campaign-scene/"):
            filename = path.removeprefix("/campaign-scene/")
            candidate = self.state.model_frames / filename
            allowed = {url.removeprefix('/campaign-scene/') for _, url, _ in scene_capture_specs(self.state.project_root) if url.startswith('/campaign-scene/')}
            if filename not in allowed or not candidate.is_file():
                self._send(b"Not found", "text/plain; charset=utf-8", 404)
                return
            self._send(candidate.read_bytes(), "image/png")
            return
        if path.startswith("/model/"):
            filename = path.removeprefix("/model/")
            allowed = {f"{slug}.webp" for slug in MODEL_PREVIEWS}
            candidate = self.state.model_images / filename
            if filename not in allowed or not candidate.is_file():
                self._send(b"Not found", "text/plain; charset=utf-8", 404)
                return
            self._send(candidate.read_bytes(), "image/webp")
            return
        if path.startswith("/asset/"):
            relative = path.removeprefix("/asset/")
            assets = self.state.project_root / "assets"
            candidate = (assets / relative).resolve()
            try:
                candidate.relative_to(assets.resolve())
            except ValueError:
                self._send(b"Not found", "text/plain; charset=utf-8", 404)
                return
            if not candidate.is_file() or candidate.suffix.lower() not in {".png", ".svg", ".json", ".ttf"}:
                self._send(b"Not found", "text/plain; charset=utf-8", 404)
                return
            payload = candidate.read_bytes()
            if candidate.suffix.lower() == ".svg":
                try:
                    validate_svg(payload)
                except ValueError:
                    self._send(b"Invalid SVG", "text/plain; charset=utf-8", 422)
                    return
            content_type = mimetypes.guess_type(candidate.name)[0] or "application/octet-stream"
            self._send(payload, content_type)
            return
        self._send(b"Not found", "text/plain; charset=utf-8", 404)


class PreviewHTTPServer(ThreadingHTTPServer):
    # Windows SO_REUSEADDR otherwise permits two catalog writers on one port.
    allow_reuse_address = False

    def server_bind(self) -> None:
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def main() -> int:
    from open_asset_catalog import main as open_window
    return open_window()


if __name__ == "__main__":
    raise SystemExit(main())
