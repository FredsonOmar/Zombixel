"""Catalog launcher plus archived standalone-publication regression helpers.

The shortcut invokes main(): URL-based light catalog, window-scoped server.
The old explicit update_catalog API is retained for historical fixture checks;
it is not used by either clickable or direct server entry point.
"""
from __future__ import annotations

import hashlib
import base64
import gzip
import io
from contextlib import contextmanager
from html.parser import HTMLParser
import html
import json
import mimetypes
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
import uuid
from urllib.parse import unquote
import webbrowser

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "Catalogo visual.html"
CACHE = ROOT / "output" / "asset_catalog_open"
STATE_FILE = CACHE / "build-state.json"
VIEWER_SOURCE = ROOT / "ferramentas" / "interactive_model_viewer.template.html"
GODOT = Path("C:/Program Files (x86)/Steam/steamapps/common/Godot Engine/godot.windows.opt.tools.64.exe")


def catalog_tool_files(root: Path) -> set[Path]:
    """Catalog entry modules/UI and explicitly referenced native tool helpers.

    Independent asset-authoring workspaces are not inputs until their outputs
    enter assets/ or a real runtime/catalog resource references their helpers.
    """
    tools = root / "ferramentas"
    selected = {p for p in tools.glob("*") if p.is_file() and p.suffix != ".pyc"}
    selected.update(p for p in (tools / "catalog_ui").rglob("*") if p.is_file())
    pending = list(selected)
    for folder in ("assets", "codigo", "cenas", "dados"):
        pending.extend(p for p in (root / folder).rglob("*")
                       if p.is_file() and p.suffix in {".gd", ".tscn", ".tres", ".gdshader"})
    visited = set()
    while pending:
        path = pending.pop()
        if path in visited or path.suffix not in {".gd", ".tscn", ".tres", ".gdshader"}:
            continue
        visited.add(path)
        for relative in re.findall(r'''["']res://(ferramentas/[^"']+)["']''', path.read_text(encoding="utf-8-sig")):
            if "%" in relative:
                relative = relative.split("%", 1)[0].rsplit("/", 1)[0] + "/"
            dependency = root / relative
            dependency.resolve().relative_to(tools.resolve())
            candidates = [p for p in dependency.rglob("*") if p.is_file()] if dependency.is_dir() else [dependency] if dependency.is_file() else []
            for candidate in candidates:
                if candidate not in selected:
                    selected.add(candidate)
                    pending.append(candidate)
    return selected


def fingerprint(root: Path = ROOT) -> str:
    """Hash all relevant inputs by path, size, mtime and bytes."""
    digest = hashlib.sha256()
    fixed = [root / "project.godot"]
    folders = [root / name for name in ("assets", "codigo", "cenas", "dados")]
    paths = list(fixed) + list(catalog_tool_files(root))
    excluded = {"__pycache__", ".godot", "output", "dist", ".regression", ".git",
                "browser-profile", "node_modules"}
    for folder in folders:
        if folder.is_dir():
            paths.extend(p for p in folder.rglob("*") if p.is_file() and not excluded.intersection(p.parts) and p.suffix != ".pyc")
    for path in sorted(set(paths)):
        if not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        digest.update(rel.encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def read_cached_state(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def _asset_data_uri(project_root: Path, cache: Path, route: str) -> str:
    if route.startswith("/asset/"):
        candidate = (project_root / "assets" / unquote(route.removeprefix("/asset/"))).resolve()
        candidate.relative_to((project_root / "assets").resolve())
    elif route == "/scene.png":
        candidate = cache / "asset-preview-3d-live.png"
    elif route.startswith("/campaign-scene/"):
        candidate = cache / "asset-preview-model-frames" / route.removeprefix("/campaign-scene/")
    elif route.startswith("/model/"):
        candidate = cache / "asset-preview-models" / route.removeprefix("/model/")
    else:
        raise ValueError(f"Rota de asset não suportada: {route}")
    if not candidate.is_file():
        raise FileNotFoundError(f"Asset de prévia ausente: {candidate}")
    mime = mimetypes.guess_type(candidate.name)[0] or "application/octet-stream"
    import base64
    return f"data:{mime};base64," + base64.b64encode(candidate.read_bytes()).decode("ascii")


def make_standalone(page: str, project_root: Path = ROOT, cache: Path = CACHE) -> str:
    """Inline every local asset and remove live polling from the served page."""
    page, removed = re.subn(r"(?m)^async function poll\(\).*?$", "", page, count=1)
    if removed != 1:
        raise ValueError("Não foi possível remover o polling do catálogo ao vivo")
    page = page.replace("poll()", "")
    page = page.replace("PRÉVIA AO VIVO · atualização automática", "CATÁLOGO OFFLINE · versão gerada")
    page = page.replace('sandbox="allow-scripts"', 'sandbox="allow-scripts allow-same-origin"')
    route_re = re.compile(r"/(?:asset/[^\s\"'<>]+|scene\.png\?v=[^\s\"'<>]+|campaign-scene/[^\s\"'<>]+|model/[^\s\"'<>]+)")
    def inline(match: re.Match[str]) -> str:
        route = match.group(0).split("?", 1)[0]
        return _asset_data_uri(project_root, cache, route)
    result = route_re.sub(inline, page)
    if re.search(r"(?:src|href)=['\"]/(?:asset/|scene\.png|model/|campaign-scene/)", result):
        raise ValueError("O HTML ainda contém referências locais não incorporadas")
    return result


class CatalogDocument(HTMLParser):
    def __init__(self, page: str):
        super().__init__(convert_charrefs=True)
        self.frames, self.images, self.tabs, self.panels = [], [], [], []
        self.image_records = []
        self._elements = []
        self.feed(page)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "iframe": self.frames.append(attrs.get("srcdoc", ""))
        panel = next((item[1] for item in reversed(self._elements) if item[1]), None)
        if tag == "img":
            self.images.append(attrs.get("src", ""))
            self.image_records.append({**attrs, 'panel': panel})
        if attrs.get("role") == "tab": self.tabs.append(attrs.get("aria-controls"))
        if attrs.get("role") == "tabpanel": self.panels.append(attrs.get("id"))
        for name in ("src", "href"):
            if attrs.get(name) and not attrs[name].startswith("data:"):
                raise ValueError(f"Recurso externo não incorporado: {tag}/{name}")
        if tag not in {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'param', 'source', 'track', 'wbr'}:
            self._elements.append((tag, attrs.get('id') if attrs.get('role') == 'tabpanel' else None))

    def handle_endtag(self, tag):
        for index in range(len(self._elements)-1, -1, -1):
            if self._elements[index][0] == tag:
                del self._elements[index:]
                break


def validate_standalone(page: str, state, project_root: Path) -> dict:
    """Validate current source inventory, actual embedded GLBs and all images."""
    import asset_preview_server as preview
    from PIL import Image
    inventory = state.inventory
    entries = inventory.get("models", [])
    if not entries:
        raise ValueError("Inventário de modelos vazio antes da publicação")
    ids = [entry["slug"] for entry in entries]
    expected = preview.expected_model_ids(project_root)
    if len(ids) != len(set(ids)) or set(ids) != expected:
        raise ValueError("Inventário de modelos incompleto/duplicado")
    document = CatalogDocument(page)
    if len(document.frames) != len(ids):
        raise ValueError("Inventário de modelos diverge dos tiles do HTML")
    embedded = {}
    for frame in document.frames:
        model = re.search(r'<script id="viewer-models" type="application/json">(.*?)</script>', frame, re.S)
        runtime = re.search(r'<script id="viewer-runtime-gzip"[^>]*>(.*?)</script>', frame, re.S)
        if not model or not runtime or "__modelViewerTest" not in frame:
            raise ValueError("Modelo sem visualizador completo")
        runtime_js = gzip.decompress(base64.b64decode(runtime[1].strip(), validate=True))
        if not runtime_js or b"GLTFLoader" not in runtime_js:
            raise ValueError("Runtime do visualizador inválido")
        models = json.loads(model[1])
        if len(models) != 1:
            raise ValueError("Tile deve conter exatamente um modelo")
        for slug, entry in models.items():
            if slug in embedded:
                raise ValueError("Modelo duplicado no HTML")
            payload = gzip.decompress(base64.b64decode(entry["gzip"], validate=True))
            meshes = preview.validate_glb(payload)
            embedded[slug] = {"sha256": hashlib.sha256(payload).hexdigest(), "meshes": meshes}
    if set(embedded) != expected:
        raise ValueError("Modelos incorporados não reconciliados")
    for entry in entries:
        if any(embedded[entry["slug"]][key] != entry[key] for key in ("sha256", "meshes")):
            raise ValueError("Modelo incorporado diverge do inventário exportado")
    image_categories = preview.classify_images(project_root)
    panels = {"panel-modelos", "panel-cena", "panel-personagens"}
    panels.update('panel-' + item['category'] for item in image_categories)
    if set(document.tabs) != panels or set(document.panels) != panels or len(document.tabs) != len(panels) or len(document.panels) != len(panels):
        raise ValueError("Abas do catálogo incompletas")
    expected_images = [(p.relative_to(project_root).as_posix(), p) for p in preview.source_images(project_root)]
    capture_images = [(source, state.scene_image if url == '/scene.png' else state.model_frames / Path(relative).name)
                      for source, url, relative in preview.scene_capture_specs(project_root)]
    expected_images += capture_images
    images = [{"source": rel, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()} for rel, p in expected_images]
    expected_by_source = {item['source']: item['sha256'] for item in images}
    category_by_source = {item['source']: item['category'] for item in image_categories}
    category_by_source.update({source: 'cena' for source, _ in capture_images})
    actual_hashes, actual_sources = [], []
    for record in document.image_records:
        uri = record.get('src', '')
        source = record.get('data-source')
        category = category_by_source.get(source)
        if not category or record.get('data-category') != category or record['panel'] != 'panel-' + category:
            raise ValueError("Categoria/ID de imagem diverge das fontes ou do painel")
        if not uri.startswith("data:image/") or ";base64," not in uri:
            raise ValueError("Imagem não incorporada")
        payload = base64.b64decode(uri.split(",", 1)[1], validate=True)
        if uri.split(";base64,", 1)[0] == "data:image/svg+xml":
            preview.validate_svg(payload)
        else:
            with Image.open(io.BytesIO(payload)) as image:
                image.verify()
        sha256 = hashlib.sha256(payload).hexdigest()
        if expected_by_source.get(source) != sha256:
            raise ValueError("Bytes de imagem divergem do ID de origem")
        actual_sources.append(source)
        actual_hashes.append(sha256)
    if len(actual_sources) != len(set(actual_sources)) or set(actual_sources) != set(expected_by_source):
        raise ValueError("IDs de imagens ausentes/duplicados")
    if sorted(actual_hashes) != sorted(entry["sha256"] for entry in images):
        raise ValueError("Inventário de imagens diverge do HTML")
    return {**inventory, "images": images, "image_categories": image_categories, "tabs": sorted(panels)}


def atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    except Exception:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise


@contextmanager
def project_lock(cache: Path, timeout: float = 600):
    """OS-owned lock: released on normal exit or killed updater, never unlinked."""
    cache.mkdir(parents=True, exist_ok=True)
    with (cache / "updater.lock").open("a+b") as stream:
        stream.seek(0, os.SEEK_END)
        if stream.tell() == 0:
            stream.write(b"\0")
            stream.flush()
        deadline = time.monotonic() + timeout
        while True:
            try:
                stream.seek(0)
                if os.name == "nt":
                    import msvcrt
                    msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.monotonic() >= deadline:
                    raise TimeoutError("Outro atualizador mantém o lock do catálogo")
                time.sleep(.1)
        try:
            yield
        finally:
            stream.seek(0)
            if os.name == "nt":
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(stream.fileno(), fcntl.LOCK_UN)


def recover_publication(output: Path, state_file: Path) -> bool:
    """Roll back a prepared, uncommitted pair; safe to repeat after interruption.

    Backups and journal are fsynced files, not an in-memory undo. This is process
    crash recovery, not a claim of multi-file atomicity or hardware durability.
    Caller must hold project_lock; do not consume/move the recovery backups.
    """
    recovery = state_file.parent / "publication"
    journal = recovery / "journal.json"
    if not journal.exists():
        return False
    record = json.loads(journal.read_text(encoding="utf-8"))
    if record.get("version") != 1:
        raise ValueError("Journal de publicação inválido; preservado para recuperação")
    pairs = (("html", output), ("state", state_file))
    # Validate BOTH backups before touching either public target.
    payloads = {}
    for key, target in pairs:
        entry = record[key]
        if entry["exists"]:
            data = (recovery / (key + ".old")).read_bytes()
            if hashlib.sha256(data).hexdigest() != entry["sha256"]:
                raise ValueError(f"Backup de recuperação inválido: {key}")
            payloads[key] = data
    for key, target in pairs:
        if key in payloads:
            atomic_write(target, payloads[key])
        else:
            target.unlink(missing_ok=True)
    journal.unlink()
    return True


def publish_pair(output: Path, state_file: Path, encoded: bytes, checkpoint: dict) -> None:
    """Bounded single-generation undo journal, committed by journal removal.

    A kill after either target replacement (even after both) rolls back on next
    open. Readers may transiently see a new HTML before commit: not a multi-file
    transaction. Only the updater's locked checkpoint determines cache reuse.
    """
    recovery = state_file.parent / "publication"
    recovery.mkdir(parents=True, exist_ok=True)
    journal = recovery / "journal.json"
    if journal.exists():
        raise RuntimeError("Publicação anterior requer recuperação antes de publicar")
    generation = uuid.uuid4().hex
    checkpoint = {**checkpoint, "generation": generation,
                  "html_sha256": hashlib.sha256(encoded).hexdigest()}
    state_data = json.dumps(checkpoint, indent=2).encode("utf-8")
    record = {"version": 1, "generation": generation}
    for key, target in (("html", output), ("state", state_file)):
        exists = target.is_file()
        data = target.read_bytes() if exists else b""
        atomic_write(recovery / (key + ".old"), data)
        record[key] = {"exists": exists, "sha256": hashlib.sha256(data).hexdigest()}
    atomic_write(journal, json.dumps(record).encode("utf-8"))
    try:
        atomic_write(output, encoded)
        atomic_write(state_file, state_data)
        if output.read_bytes() != encoded or state_file.read_bytes() != state_data:
            raise OSError("Falha na verificação da publicação do catálogo")
        journal.unlink()  # commit point; fixed .old files retain at most one pair
    except Exception:
        recover_publication(output, state_file)
        raise


def update_catalog(open_browser: bool = True, project_root: Path = ROOT) -> dict:
    # Fingerprint and checkpoint MUST be read after acquiring the project lock.
    with project_lock(project_root / "output" / "asset_catalog_open"):
        result = _update_locked(project_root)
    if open_browser:
        webbrowser.open(Path(result["path"]).resolve().as_uri())
    return result


def _update_locked(project_root: Path) -> dict:
    output = project_root / "Catalogo visual.html"
    cache = project_root / "output" / "asset_catalog_open"
    state_file = cache / "build-state.json"
    viewer_source = project_root / "ferramentas" / "interactive_model_viewer.template.html"
    recover_publication(output, state_file)
    current = fingerprint(project_root)
    old = read_cached_state(state_file)
    if output.is_file() and old.get("schema") == 2 and old.get("fingerprint") == current and old.get("html_sha256") == hashlib.sha256(output.read_bytes()).hexdigest():
        result = {"rebuilt": False, "path": str(output), "fingerprint": current}
        return result

    cache.mkdir(parents=True, exist_ok=True)
    from PIL import Image  # noqa: F401 - fail early with a clear dependency error.
    sys.path.insert(0, str(project_root / "ferramentas"))
    import asset_preview_server as preview

    state = preview.PreviewState(cache, str(GODOT) if GODOT.is_file() else None, project_root)
    state.interactive_viewer = viewer_source
    state.version = current[:16]
    if not state.capture_scene():
        raise RuntimeError(state.capture_status)
    page = preview.make_page(state, lightweight=False)  # archived portable API only
    standalone = make_standalone(page, project_root, cache)
    if "/api/version" in standalone or "fetch('/api/" in standalone:
        raise ValueError("O HTML independente contém chamadas de polling")
    encoded = standalone.encode("utf-8")
    inventory = validate_standalone(standalone, state, project_root)
    if fingerprint(project_root) != current:
        raise RuntimeError("Fontes alteradas durante a captura; reabra para gerar uma versão consistente")
    publish_pair(output, state_file, encoded, {"schema": 2, "fingerprint": current, "generated_at": time.time(), "html_bytes": len(encoded), "inventory": inventory})
    result = {"rebuilt": True, "path": str(output), "fingerprint": current, "html_bytes": len(encoded)}
    return result


def show_error(message: str) -> None:
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, message, "Falha ao atualizar o catálogo visual", 0x10)
    except Exception:
        print(message, file=sys.stderr)


def main() -> int:
    try:
        import light_asset_catalog
        result = light_asset_catalog.main()
        atomic_write(CACHE / 'last-window-result.json', json.dumps(result, indent=2).encode())
        return 0
    except Exception:
        message = "A atualização do catálogo falhou. A última versão válida foi preservada, se disponível.\n\n" + traceback.format_exc()
        atomic_write(CACHE / 'last-error.txt', message.encode('utf-8'))
        show_error(message)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
