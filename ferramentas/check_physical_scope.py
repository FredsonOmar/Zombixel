"""Focused isolated validation; uses the unchanged central runner parser."""
import argparse
import hashlib
import importlib.util
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("project_regression", ROOT / ".regression/run.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("suites", nargs="*")
    parser.add_argument("--graphical", action="store_true")
    parser.add_argument("--keep", action="store_true")
    args = parser.parse_args()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    output = ROOT / ".regression/state" / ("physical-scope-" + stamp)
    output.mkdir(parents=True)
    project = runner.preparar_copia(ROOT, output / "project")
    # Never share a live user's application data, even if a fixture regresses.
    config = project / "project.godot"
    text = config.read_text(encoding="utf-8")
    text = text.replace('config/name=', 'config/use_custom_user_dir=true\nconfig/custom_user_dir="physical-scope-' + stamp + '"\nconfig/name=', 1)
    config.write_text(text, encoding="utf-8")
    engine = "C:/Program Files (x86)/Steam/steamapps/common/Godot Engine/godot.windows.opt.tools.64.exe"
    manifest = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                for folder in ("scripts", "scenes", "tests", "assets")
                for p in (ROOT / folder).rglob("*") if p.is_file()}
    (output / "sources.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    imported = runner.executar_processo([engine, "--headless", "--path", str(project), "--editor", "--import"], project, 180, output / "import.log")
    results = []
    suites = args.suites or [s["script"] for s in runner.descobrir_testes(ROOT)]
    for suite in suites:
        path = suite if suite.startswith("tests/") else "tests/" + suite
        if not path.endswith(".gd"):
            path += ".gd"
        command = [engine, "--path", str(project), "--fixed-fps", "60", "--audio-driver", "Dummy"]
        if not args.graphical:
            command.append("--headless")
        command += ["--script", "res://" + path]
        run = runner.executar_processo(command, project, 240, output / (Path(path).stem + ".log"))
        result = runner.validar_saida(run["texto"], run["codigo"], "json")
        results.append({"script": path, **result, "seconds": run["segundos"], "exit": run["codigo"]})
        print(path, json.dumps(result, ensure_ascii=False), flush=True)
    import_ok = imported["codigo"] == 0 and not any(s in imported["texto"] for s in ("SCRIPT ERROR:", "ERROR:", "Parse Error:"))
    report = {"import_ok": import_ok, "results": results, "project": str(project)}
    (output / "summary.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("REPORT", output / "summary.json", flush=True)
    return 0 if import_ok and results and all(x["status"] == "aprovado" for x in results) else 1

if __name__ == "__main__":
    raise SystemExit(main())
