"""Focused Godot validation in the project's existing isolated-copy workflow."""
import argparse
import importlib.util
from pathlib import Path
import sys
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("regression_runner", ROOT / ".regression/run.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("script")
    parser.add_argument("--graphical", action="store_true")
    args = parser.parse_args()
    target = ROOT / ".regression/state" / ("focused-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ"))
    project = runner.preparar_copia(ROOT, target / "project")
    godot = "C:/Program Files (x86)/Steam/steamapps/common/Godot Engine/godot.windows.opt.tools.64.exe"
    imported = runner.executar_processo([godot, "--headless", "--path", str(project), "--editor", "--import"], project, 180, target / "import.log")
    if imported["codigo"] or "SCRIPT ERROR:" in imported["texto"] or "ERROR:" in imported["texto"]:
        print(imported["texto"])
        sys.exit(1)
    command = [godot, "--path", str(project), "--fixed-fps", "60", "--audio-driver", "Dummy", "--script", "res://" + args.script]
    if not args.graphical:
        command.append("--headless")
    result = runner.executar_processo(command, project, 90, target / "runtime.log")
    print(result["texto"])
    print("VALIDATION_DIR", target)
    sys.exit(result["codigo"])
