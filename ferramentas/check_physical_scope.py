"""Focused isolated Godot validation using the central runner's suite contracts."""
import argparse
import hashlib
import importlib.util
import json
import os
import re
import shutil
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("suites", nargs="*", help="Godot suite names or exact script paths")
    parser.add_argument("--graphical", action="store_true")
    parser.add_argument("--keep", action="store_true", help="Retain the isolated project as well as logs")
    parser.add_argument("--godot", default=os.environ.get("GODOT_EXE") or os.environ.get("GODOT_BIN") or DEFAULT_ENGINE)
    parser.add_argument("--import-timeout", type=int, default=900)
    parser.add_argument("--list", action="store_true", help="List selected suites without copying or importing")
    args = parser.parse_args()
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
