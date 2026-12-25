"""Focused isolated Godot validation using the central runner's suite contracts."""
import argparse
import base64
import hashlib
import importlib.util
import json
import os
import re
import shutil
import struct
from urllib.parse import unquote, unquote_to_bytes, urlsplit
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ENGINE = "C:/Program Files (x86)/Steam/steamapps/common/Godot Engine/godot.windows.opt.tools.64.exe"
spec = importlib.util.spec_from_file_location("project_regression", ROOT / ".regression/run.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


def select_suites(requested):
    available = [s for s in runner.descobrir_testes(ROOT) if s["motor"] == "godot"]
    if not requested:
        return available
    selected = {}
    for name in requested:
        name = name.replace("\\", "/").removeprefix("res://")
        matches = [s for s in available if name == s["nome"]]
        if not matches:
            matches = [s for s in available if name == s["script"] or name == s["script"].removesuffix(".gd")]
        if not matches:
            raise ValueError(f"Unknown Godot suite: {name}")
        for suite in matches:
            selected[suite["nome"]] = suite
    return list(selected.values())


def snapshot_hashes(project):
    """Hash the actual isolated inputs, before import generates any files."""
    paths = [project / name for name in ("project.godot", "icon.svg", "icon.svg.import")]
    for folder in ("assets", "cenas", "codigo", "dados", "ferramentas", "testes", "tests", "tools"):
        paths.extend((project / folder).rglob("*"))
    result = {}
    for path in sorted(paths):
        if path.is_file():
            with path.open("rb") as stream:
                result[path.relative_to(project).as_posix()] = hashlib.file_digest(stream, "sha256").hexdigest()
    return result


def import_succeeded(run):
    return (run["codigo"] == 0 and not run["timeout"]
            and not re.search(r"(?mi)^\s*(?:SCRIPT ERROR:|ERROR:|Parse Error:)", run["texto"]))


def suite_command(engine, project, suite, graphical, engine_log):
    command = [engine, "--path", str(project), "--fixed-fps", "60", "--audio-driver", "Dummy"]
    if not graphical and not suite["grafico"]:
        command.append("--headless")
    command += ["--script", "res://" + suite["script"], "--log-file", str(engine_log)]
    if suite["argumentos"]:
        command += ["--", *suite["argumentos"]]
    return command


def audit_glb(path):
    """Read-only GLB 2.0 container and core dependency preflight, not schema validation."""
    path = Path(path)
    report = {"path": str(path), "sha256": None, "bytes": 0,
              "errors": [], "warnings": [], "external_resources": []}
    errors = report["errors"]

    def integer(value, minimum=0):
        return type(value) is int and value >= minimum

    def ref(value, collection, label):
        if not integer(value) or value >= len(collection):
            errors.append(f"{label}: invalid index {value!r}")
            return False
        return True

    def resource(uri, label):
        if not isinstance(uri, str) or not uri:
            errors.append(f"{label}: invalid URI")
            return None
        if re.search(r"%(?![0-9a-fA-F]{2})", uri):
            errors.append(f"{label}: invalid URI percent escape")
            return None
        if uri.startswith("data:"):
            try:
                metadata, payload = uri.split(",", 1)
                data = unquote_to_bytes(payload)
                if metadata.endswith(";base64"):
                    data = base64.b64decode(data, validate=True)
                if not data:
                    raise ValueError("empty data")
                return len(data)
            except ValueError as error:
                errors.append(f"{label}: invalid data URI ({error})")
                return None
        try:
            parsed = urlsplit(uri)
            relative = unquote(parsed.path, errors="strict")
            if parsed.scheme or parsed.netloc or parsed.query or parsed.fragment or "\\" in relative:
                raise ValueError("only local relative resource URIs are allowed")
            target = (path.parent / relative).resolve()
            if not relative or Path(relative).is_absolute() or not target.is_relative_to(path.parent.resolve()):
                raise ValueError("resource outside model directory")
            if not target.is_file():
                raise ValueError("missing external resource")
            with target.open("rb") as stream:
                if stream.read(43).startswith(b"version https://git-lfs.github.com/spec/v1"):
                    raise ValueError("unhydrated LFS resource")
            size = target.stat().st_size
            if not size:
                raise ValueError("empty resource")
            report["external_resources"].append(uri)
            return size
        except (OSError, ValueError) as error:
            errors.append(f"{label}: {uri!r}: {error}")
            return None

    try:
        with path.open("rb") as stream:
            report["bytes"] = path.stat().st_size
            report["sha256"] = hashlib.file_digest(stream, "sha256").hexdigest()
            stream.seek(0)
            if stream.read(43).startswith(b"version https://git-lfs.github.com/spec/v1"):
                raise ValueError("unhydrated Git LFS pointer")
            stream.seek(0)
            magic, version, total = struct.unpack("<4sII", stream.read(12))
            if magic != b"glTF" or version != 2 or total != report["bytes"]:
                raise ValueError("invalid GLB magic, version or declared length")
            document = None
            binary_size = None
            index = 0
            while stream.tell() < total:
                size, kind = struct.unpack("<I4s", stream.read(8))
                if size % 4 or stream.tell() + size > total:
                    raise ValueError("invalid GLB chunk length or alignment")
                if index == 0 and kind != b"JSON":
                    raise ValueError("first GLB chunk must be JSON")
                if kind == b"JSON":
                    if index != 0:
                        raise ValueError("duplicate or misplaced JSON chunk")
                    document = json.loads(stream.read(size).decode("utf-8"))
                elif kind == b"BIN\0":
                    if index != 1 or binary_size is not None:
                        raise ValueError("duplicate or misplaced BIN chunk")
                    binary_size = size
                    stream.seek(size, 1)
                else:
                    report["warnings"].append(f"unknown chunk: {kind!r}")
                    stream.seek(size, 1)
                index += 1
        if not isinstance(document, dict) or not isinstance(document.get("asset"), dict):
            raise ValueError("missing glTF asset metadata")
        if document["asset"].get("version") != "2.0":
            raise ValueError("unsupported glTF asset version")

        def records(name):
            values = document.get(name, [])
            if not isinstance(values, list) or any(not isinstance(x, dict) for x in values):
                raise ValueError(f"{name} must be an array of objects")
            return values

        buffers = records("buffers")
        views = records("bufferViews")
        images = records("images")
        textures = records("textures")
        accessors = records("accessors")
        meshes = records("meshes")
        materials = records("materials")
        nodes = records("nodes")
        report["counts"] = {"meshes": len(meshes), "materials": len(materials),
                            "images": len(images), "textures": len(textures), "nodes": len(nodes)}
        for i, buffer in enumerate(buffers):
            label = f"buffers[{i}]"
            length = buffer.get("byteLength")
            if not integer(length, 1):
                errors.append(f"{label}: invalid byteLength")
                continue
            if "uri" in buffer:
                actual = resource(buffer["uri"], label)
                if actual is not None and actual < length:
                    errors.append(f"{label}: resource smaller than byteLength")
            elif i != 0 or binary_size is None or not length <= binary_size <= length + 3:
                errors.append(f"{label}: missing or inconsistent BIN chunk")
        if binary_size is not None and (not buffers or "uri" in buffers[0]):
            errors.append("BIN chunk has no embedded buffer")
        for i, view in enumerate(views):
            label = f"bufferViews[{i}]"
            offset, length = view.get("byteOffset", 0), view.get("byteLength")
            if ref(view.get("buffer"), buffers, label):
                limit = buffers[view["buffer"]].get("byteLength")
                if not integer(offset) or not integer(length, 1) or not integer(limit, 1) or offset + length > limit:
                    errors.append(f"{label}: exceeds declared buffer bounds")
        for i, image in enumerate(images):
            label = f"images[{i}]"
            if "uri" in image and "bufferView" not in image:
                resource(image["uri"], label)
            elif "bufferView" in image and "uri" not in image:
                ref(image["bufferView"], views, label)
                if not isinstance(image.get("mimeType"), str):
                    errors.append(f"{label}: missing MIME type")
            else:
                errors.append(f"{label}: expected exactly one image source")
        for i, texture in enumerate(textures):
            if "source" in texture:
                ref(texture["source"], images, f"textures[{i}].source")
        for i, accessor in enumerate(accessors):
            if "bufferView" in accessor:
                ref(accessor["bufferView"], views, f"accessors[{i}].bufferView")
        for i, mesh in enumerate(meshes):
            primitives = mesh.get("primitives")
            if not isinstance(primitives, list) or not primitives:
                errors.append(f"meshes[{i}]: missing primitives")
                continue
            for j, primitive in enumerate(primitives):
                label = f"meshes[{i}].primitives[{j}]"
                if not isinstance(primitive, dict) or not isinstance(primitive.get("attributes"), dict):
                    errors.append(f"{label}: invalid attributes")
                    continue
                for name, value in primitive["attributes"].items():
                    ref(value, accessors, f"{label}.{name}")
                for field, collection in (("indices", accessors), ("material", materials)):
                    if field in primitive:
                        ref(primitive[field], collection, f"{label}.{field}")
        for i, node in enumerate(nodes):
            if "mesh" in node:
                ref(node["mesh"], meshes, f"nodes[{i}].mesh")
        if document.get("extensionsRequired"):
            report["warnings"].append("Required extensions are not validated by this preflight")
    except (OSError, ValueError, struct.error, RecursionError) as error:
        errors.append(str(error))
    report["external_resources"] = sorted(set(report["external_resources"]))
    report["status"] = "failed" if errors else "passed"
    return report


def audit_paths(paths):
    files = set()
    for name in paths:
        path = Path(name)
        if path.is_dir():
            files.update(p.resolve() for p in path.rglob("*") if p.is_file() and p.suffix.lower() == ".glb")
        else:
            files.add(path.resolve())
    results = [audit_glb(p) for p in sorted(files)]
    return {"checked": len(results), "passed": sum(r["status"] == "passed" for r in results),
            "failed": sum(r["status"] == "failed" for r in results), "results": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("suites", nargs="*", help="Godot suite names or exact script paths")
    parser.add_argument("--graphical", action="store_true")
    parser.add_argument("--keep", action="store_true", help="Retain the isolated project as well as logs")
    parser.add_argument("--godot", default=os.environ.get("GODOT_EXE") or os.environ.get("GODOT_BIN") or DEFAULT_ENGINE)
    parser.add_argument("--import-timeout", type=int, default=900)
    parser.add_argument("--list", action="store_true", help="List selected suites without copying or importing")
    parser.add_argument("--audit-glb", nargs="+", metavar="PATH", help="Audit GLBs or directories without Godot")
    args = parser.parse_args()
    if args.audit_glb:
        if args.suites or args.list:
            parser.error("--audit-glb cannot be combined with suite selection")
        report = audit_paths(args.audit_glb)
        print(json.dumps(report, ensure_ascii=True, indent=2))
        return 1 if report["failed"] else 0 if report["checked"] else 2
    if args.import_timeout <= 0:
        parser.error("--import-timeout must be positive")
    try:
        suites = select_suites(args.suites)
    except ValueError as error:
        parser.error(str(error))
    if not suites:
        parser.error("No Godot suites discovered")
    if args.list:
        for suite in suites:
            print(suite["nome"], suite["script"], suite["protocolo"], *suite["argumentos"])
        return 0
    if not (ROOT / "assets").is_dir() or not any((ROOT / "assets").iterdir()):
        print("BLOCKED: assets directory is missing or empty; hydrate the worktree first.")
        return 2

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    output = ROOT / ".regression/state" / ("physical-scope-" + stamp)
    output.mkdir(parents=True)
    project = output / "project"
    report = {"import_ok": False, "results": [], "project": str(project), "project_retained": args.keep}
    code = 1
    try:
        version = runner.executar_processo([args.godot, "--version"], ROOT, 15, output / "godot-version.log")
        if version["codigo"] != 0 or not re.search(r"^4\.\d+", version["texto"]):
            report["problem"] = "Godot 4 unavailable or invalid"
            return 2
        report["engine_version"] = version["texto"].strip()
        runner.preparar_copia(ROOT, project)
        # Never share a live user's application data, even if a fixture regresses.
        config = project / "project.godot"
        config_text = config.read_text(encoding="utf-8")
        config_text = re.sub(r"(?m)^config/(?:use_custom_user_dir|custom_user_dir)=.*\n?", "", config_text)
        if "[application]" not in config_text:
            raise ValueError("project.godot has no [application] section")
        config_text = config_text.replace("[application]", '[application]\nconfig/use_custom_user_dir=true\nconfig/custom_user_dir="physical-scope-' + stamp + '"', 1)
        config.write_text(config_text, encoding="utf-8")
        (output / "sources.json").write_text(json.dumps(snapshot_hashes(project), indent=2), encoding="utf-8")
        imported = runner.executar_processo(
            [args.godot, "--headless", "--path", str(project), "--editor", "--import",
             "--log-file", str(output / "import-engine.log")],
            project, args.import_timeout, output / "import.log")
        report["import_ok"] = import_succeeded(imported)
        report["import_exit"] = imported["codigo"]
        report["import_timeout"] = imported["timeout"]
        if not report["import_ok"]:
            report["problem"] = "Import failed; suites were not executed"
            print(report["problem"], flush=True)
            return 1
        for suite in suites:
            name = suite["nome"]
            command = suite_command(args.godot, project, suite, args.graphical, output / (name + "-engine.log"))
            run = runner.executar_processo(command, project, 240, output / (name + ".log"))
            result = runner.validar_saida(run["texto"], run["codigo"], suite["protocolo"])
            if run["timeout"]:
                result["status"] = "falhou"
            report["results"].append({**suite, **result, "seconds": run["segundos"], "exit": run["codigo"], "timeout": run["timeout"]})
            print(name, json.dumps(result, ensure_ascii=False), flush=True)
        code = 0 if report["results"] and all(x["status"] == "aprovado" for x in report["results"]) else 1
    except (OSError, ValueError) as error:
        report["problem"] = str(error)
        print("ERROR:", error, flush=True)
    finally:
        try:
            artifacts = project / "output/validation"
            if artifacts.is_dir() and any(artifacts.iterdir()):
                shutil.copytree(artifacts, output / "artifacts")
            if not args.keep and project.exists():
                shutil.rmtree(project)
        except OSError as error:
            report["cleanup_error"] = str(error)
            code = 1
        report["project_retained"] = project.exists()
        (output / "summary.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print("REPORT", output / "summary.json", flush=True)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
