from __future__ import annotations

import importlib.util
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

tempfile.tempdir = 'C:/Users/Freds/AppData/Local/hermes/cache/scratch'

SCRIPT = Path(__file__).with_name("open_asset_catalog.py")
spec = importlib.util.spec_from_file_location("open_asset_catalog", SCRIPT)
assert spec and spec.loader
catalog = importlib.util.module_from_spec(spec)
spec.loader.exec_module(catalog)
sys_path_tools = str(SCRIPT.parent)
if sys_path_tools not in sys.path:
    sys.path.insert(0, sys_path_tools)
import asset_preview_server


class CatalogUpdaterTests(unittest.TestCase):
    def project(self, root: Path) -> None:
        for folder in ("assets", "cenas", "codigo", "ferramentas"):
            (root / folder).mkdir(parents=True, exist_ok=True)
        (root / "project.godot").write_text("cfg", encoding="utf-8")
        (root / "assets" / "image.png").write_bytes(b"asset-v1")
        (root / "cenas" / "scene.tscn").write_text("scene-v1", encoding="utf-8")
        (root / "codigo" / "logic.gd").write_text("logic-v1", encoding="utf-8")
        (root / "ferramentas" / "builder.py").write_text("tool-v1", encoding="utf-8")

    def test_fingerprint_tracks_all_required_sources_but_not_output(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.project(root)
            first = catalog.fingerprint(root)
            (root / "output").mkdir()
            (root / "output" / "noise.bin").write_bytes(b"ignored")
            self.assertEqual(first, catalog.fingerprint(root))
            for rel in ("assets/image.png", "cenas/scene.tscn", "codigo/logic.gd", "ferramentas/builder.py"):
                path = root / rel
                path.write_bytes(path.read_bytes() + b"-changed")
                self.assertNotEqual(first, catalog.fingerprint(root), rel)
                first = catalog.fingerprint(root)

    def test_unchanged_open_reuses_html_without_rebuilding(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.project(root)
            output = root / "Catalogo visual.html"
            output.write_text("last-good", encoding="utf-8")
            state = root / "output" / "asset_catalog_open" / "build-state.json"
            state.parent.mkdir(parents=True)
            state.write_text(json.dumps({"schema": 2, "fingerprint": catalog.fingerprint(root), "html_sha256": hashlib.sha256(output.read_bytes()).hexdigest()}), encoding="utf-8")
            with patch.object(catalog.webbrowser, "open") as opened:
                result = catalog.update_catalog(open_browser=True, project_root=root)
            self.assertFalse(result["rebuilt"])
            self.assertEqual(output.read_text(encoding="utf-8"), "last-good")
            opened.assert_called_once()

    def test_changed_open_attempts_capture_and_preserves_last_good_on_failure(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.project(root)
            output = root / "Catalogo visual.html"
            output.write_text("last-good", encoding="utf-8")
            cache = root / "output" / "asset_catalog_open"
            cache.mkdir(parents=True)
            (cache / "build-state.json").write_text(json.dumps({"fingerprint": "old"}), encoding="utf-8")
            with patch.object(asset_preview_server.PreviewState, "capture_scene", return_value=False):
                with self.assertRaisesRegex(RuntimeError, "Aguardando captura 3D"):
                    catalog.update_catalog(open_browser=False, project_root=root)
            self.assertEqual(output.read_text(encoding="utf-8"), "last-good")

    def test_atomic_write_replaces_complete_file(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "catalog.html"
            path.write_bytes(b"old")
            catalog.atomic_write(path, b"new-complete")
            self.assertEqual(path.read_bytes(), b"new-complete")
            self.assertEqual(list(Path(temp).glob("*.tmp")), [])

    def test_changed_open_rebuilds_and_next_open_reuses_result(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.project(root)
            output = root / "Catalogo visual.html"
            output.write_text("old-version", encoding="utf-8")
            cache = root / "output" / "asset_catalog_open"
            cache.mkdir(parents=True)
            (cache / "build-state.json").write_text(json.dumps({"fingerprint": "old"}), encoding="utf-8")
            page = "<b>PRÉVIA AO VIVO · atualização automática</b>\nasync function poll(){fetch('/api/version')}\nwindow.addEventListener('load',()=>{poll()});"
            with patch.object(asset_preview_server.PreviewState, "capture_scene", return_value=True), patch.object(asset_preview_server, "make_page", return_value=page), patch.object(catalog.webbrowser, "open"), patch.object(catalog, "validate_standalone", return_value={}):
                rebuilt = catalog.update_catalog(open_browser=False, project_root=root)
                self.assertTrue(rebuilt["rebuilt"])
                generated = output.read_text(encoding="utf-8")
                self.assertIn("CATÁLOGO OFFLINE", generated)
                self.assertNotIn("poll()", generated)
                self.assertNotIn("/api/version", generated)
                reused = catalog.update_catalog(open_browser=False, project_root=root)
            self.assertFalse(reused["rebuilt"])
            self.assertEqual(output.read_text(encoding="utf-8"), generated)


if __name__ == "__main__":
    unittest.main(verbosity=2)
