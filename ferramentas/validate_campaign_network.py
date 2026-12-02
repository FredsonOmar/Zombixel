"""Isolated real ENet regression. No project scene, microphone or external bind.

Usage: python ferramentas/validate_campaign_network.py [--unit-only]
Logs are private .regression/state/network-* artifacts, not gameplay saves.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import json
import re
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
GODOT = Path("C:/Program Files (x86)/Steam/steamapps/common/Godot Engine/godot.windows.opt.tools.64.exe")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--unit-only", action="store_true")
    parser.add_argument("--godot", type=Path, default=GODOT)
    args = parser.parse_args()
    target = ROOT / ".regression/state" / ("network-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ"))
    project = target / "project"
    project.mkdir(parents=True)
    (project / "project.godot").write_text('config_version=5\n[application]\nconfig/name="Isolated campaign network checks"\n[rendering]\nrenderer/rendering_method="gl_compatibility"\n', encoding="utf-8")
    for name in ("scripts/campaign_network.gd", "scripts/campaign_voice.gd", "tests/campaign_network_checks.gd", "tests/network_peer_probe.gd"):
        source = ROOT / name
        if not source.is_file():
            print("FAIL required dependency missing:", source)
            return 1
        destination = project / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
    print("VALIDATION_DIR", target, flush=True)
    if not args.godot.is_file():
        print("BLOCKED: Godot executable missing")
        return 2
    cmd = [str(args.godot), "--headless", "--path", str(project), "--audio-driver", "Dummy"]
    try:
        result = subprocess.run(cmd + ["--script", "res://tests/campaign_network_checks.gd"], capture_output=True, text=True, timeout=30)
    except subprocess.TimeoutExpired as exc:
        output = exc.stdout or b""
        errors = exc.stderr or b""
        text = (output.decode(errors="replace") if isinstance(output, bytes) else output) + (errors.decode(errors="replace") if isinstance(errors, bytes) else errors)
        (target / "unit.log").write_text(text, encoding="utf-8")
        print(text, "\nFAIL unit watchdog timeout")
        return 1
    (target / "unit.log").write_text(result.stdout + result.stderr, encoding="utf-8")
    print(result.stdout + result.stderr, flush=True)
    text = result.stdout + result.stderr
    if not valid_unit_log(text, result.returncode):
        print("FAIL unit result must contain 35 unique checks and one matching RESULT JSON without errors", flush=True)
        return 1
    if args.unit_only:
        return 0
    return integration(cmd, target)


class Harness:
    def __init__(self, cmd, target):
        self.cmd, self.target = cmd, target
        self.control = target / "control"
        self.control.mkdir()
        self.processes, self.logs, self.checks = {}, {}, []
        self.serial = 0
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.bind(("127.0.0.1", 0))
            self.port = sock.getsockname()[1]

    def start(self, label, mode="client", code="private-loopback-test"):
        log = self.target / (label + ".log")
        handle = log.open("w", encoding="utf-8")
        process = subprocess.Popen(self.cmd + ["--script", "res://tests/network_peer_probe.gd", "--", label, mode, str(self.port), str(self.control), code], stdout=handle, stderr=subprocess.STDOUT)
        self.processes[label], self.logs[label] = process, (log, handle)
        self.wait(label, "started")

    def events(self, label):
        text = self.logs[label][0].read_text(encoding="utf-8", errors="replace")
        if bad_log(text):
            raise RuntimeError(f"Godot error in {label}:\n{text[-6000:]}")
        events = []
        for line in text.splitlines():
            if line.startswith("EVENT "):
                try:
                    events.append(json.loads(line[6:]))
                except json.JSONDecodeError:
                    continue  # A line may be read while the print is flushing.
        return events

    def wait(self, label, kind, predicate=lambda event: True, after=0, timeout=12):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            for event in self.events(label)[after:]:
                if event["event"] == kind and predicate(event):
                    return event
            if self.processes[label].poll() is not None:
                raise RuntimeError(f"{label} exited before {kind}: {self.logs[label][0].read_text(encoding='utf-8')[-6000:]}")
            time.sleep(0.025)
        raise RuntimeError(f"Timed out waiting {label}/{kind}: {self.logs[label][0].read_text(encoding='utf-8')[-6000:]}")

    def ask(self, label, op, **data):
        self.serial += 1
        serial = self.serial
        path = self.control / (label + ".request.json")
        if path.exists():
            raise RuntimeError(f"Unconsumed request: {label}")
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(dict(op=op, request=serial, **data)), encoding="utf-8")
        temp.replace(path)
        return self.wait(label, "ack", lambda event: event["request"] == serial)

    def status(self, label):
        after = len(self.events(label))
        self.ask(label, "status")
        return self.wait(label, "status", after=after)

    def check(self, condition, name):
        self.checks.append(dict(name=name, passed=bool(condition)))
        print(("PASS " if condition else "FAIL ") + name, flush=True)
        if not condition:
            raise RuntimeError(name)

    def stop(self, label):
        process = self.processes[label]
        if process.poll() is None:
            # quit() may exit before the ack has been flushed; it still prints.
            self.ask(label, "quit")
            process.wait(timeout=8)
        self.check(process.returncode == 0, label + " exits cleanly")
        self.events(label)

    def cleanup(self):
        for process in self.processes.values():
            if process.poll() is None:
                process.terminate()
        for process in self.processes.values():
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
        for _, handle in self.logs.values():
            handle.close()


def valid_unit_log(text, returncode):
    """Require all 35 checks, unique labels and an exact standard RESULT JSON."""
    if returncode or bad_log(text) or re.search(r"(?mi)^\s*(?:Parse Error:|Traceback \(most recent call last\))", text):
        return False
    markers = re.findall(r"^RESULT (.*)$", text, re.MULTILINE)
    if len(markers) != 1:
        return False
    try:
        summary = json.loads(markers[0])
    except (ValueError, TypeError):
        return False
    passed = re.findall(r"^PASS (.*)$", text, re.MULTILINE)
    failed = re.findall(r"^FAIL (.*)$", text, re.MULTILINE)
    labels = passed + failed
    return (
        isinstance(summary, dict)
        and summary.get("passed") == passed
        and summary.get("failed") == failed
        and len(passed) == 35
        and not failed
        and all(labels)
        and len(set(labels)) == len(labels)
    )


def bad_log(text):
    return any(marker in text for marker in ("SCRIPT ERROR", "ERROR:", "FAIL ", "WARNING:"))


def integration(cmd, target):
    h = Harness(cmd, target)
    error, evidence = None, {}
    try:
        h.start("host", "host")
        h.check(h.status("host")["invite"] == f"127.0.0.1:{h.port}#private-loopback-test", "invitation exposes address, port and access code")
        h.start("wrongcode", code="incorrect")
        h.wait("wrongcode", "closed")
        h.check(not h.status("wrongcode")["active"] and len(h.status("host")["peers"]) == 1, "wrong invitation code rejected before admission")
        h.stop("wrongcode")
        clients = [f"client{i}" for i in range(1, 8)]
        for label in clients:
            h.start(label)
            h.wait(label, "identity")
        host = h.status("host")
        deadline = time.monotonic() + 8
        while len(host["peers"]) != 8 and time.monotonic() < deadline:
            time.sleep(0.05)
            host = h.status("host")
        h.check(len(host["peers"]) == 8, "seven clients plus host admitted")
        pids = {label: h.processes[label].pid for label in ["host"] + clients}
        h.check(len(set(pids.values())) == 8 and all(h.processes[x].poll() is None for x in pids), "eight distinct live OS Godot processes simultaneously")
        evidence["eight_simultaneous_pids"] = pids
        identities = {label: h.wait(label, "identity")["identity"] for label in clients}
        peer_for = {label: next(int(peer) for peer, identity in host["peers"].items() if identity == identities[label]) for label in clients}
        h.check(len(set(host["peers"].values())) == 8, "host assigns eight unique persistent identities")
        for label in clients:
            status = h.status(label)
            deadline = time.monotonic() + 5
            while len(status["peers"]) != 8 and time.monotonic() < deadline:
                time.sleep(0.05)
                status = h.status(label)
            h.check(len(status["peers"]) == 8, label + " authenticated roster")
        h.start("ninth")
        h.wait("ninth", "closed", timeout=12)
        h.check(not h.status("ninth")["active"] and len(h.status("host")["peers"]) == 8, "ninth total player rejected without disturbing eight participants")
        h.stop("ninth")
        for index, label in enumerate(clients):
            before = len(h.events("host"))
            payload = {"action": "move", "sequence": index, "peer_id": 1, "identity": "forged-host", "position": [999, 999]}
            h.check(h.ask(label, "submit", data=payload)["result"] == 0, label + " submits command")
            got = h.wait("host", "command", lambda e: e["data"].get("sequence") == index, after=before)
            h.check(got["peer"] == peer_for[label] and got["identity"] == identities[label] and got["data"] == payload, label + " sender from authenticated socket, not forged payload")
        for index, label in enumerate(clients):
            state = {"recipient": identities[label], "map": {"fog": [index]}, "session": {"xp": index + 10}, "chunks": [index]}
            h.check(h.ask("host", "snapshot", peer=peer_for[label], data=state)["result"] == 0, "host sends private snapshot to " + label)
            got = h.wait(label, "snapshot", lambda e: e["state"].get("recipient") == identities[label])
            h.check(got["state"] == state, label + " own map/session/chunks unchanged")
        time.sleep(0.3)
        for label in clients:
            states = [e["state"] for e in h.events(label) if e["event"] == "snapshot"]
            h.check(len(states) == 1 and states[0]["recipient"] == identities[label], label + " never receives ally fog or XP")
        h.check(h.ask("host", "broadcast", data={"public_clock": 123})["result"] == 0, "host broadcasts explicitly public state")
        for label in clients:
            h.check(h.wait(label, "snapshot", lambda e: e["state"].get("public_clock") == 123)["state"] == {"public_clock": 123}, label + " receives public broadcast")
        h.check(h.ask("host", "snapshot", peer=2147483646, data={"secret": True})["result"] != 0, "private snapshot rejects unauthenticated recipient")
        h.check(h.ask("client2", "snapshot", peer=peer_for["client1"], data={"forged": True})["result"] != 0, "client cannot publish targeted snapshot")
        h.check(h.ask("client2", "broadcast", data={"forged": True})["result"] != 0, "client cannot broadcast authority state")
        before = len(h.events("host"))
        h.ask("client2", "raw", data={"type": "snapshot", "data": {"forged": True}})
        h.wait("host", "network_error", lambda e: "rejected" in e["reason"], after=before)
        h.check(not any(e["event"] == "snapshot" for e in h.events("host")), "forged client snapshot rejected on real wire")
        large = {"large": "z" * 150000, "recipient": identities["client3"]}
        h.check(h.ask("host", "snapshot", peer=peer_for["client3"], data=large)["result"] == 0, "150000-byte bounded snapshot accepted")
        h.check(h.wait("client3", "snapshot", lambda e: "large" in e["state"])["state"] == large, "fragmented 150000-byte snapshot arrives intact")
        h.check(h.ask("host", "snapshot", peer=peer_for["client3"], data={"large": "z" * 197000})["result"] != 0, "oversized outgoing snapshot rejected")
        h.check(h.ask("client3", "submit", data={"large": "z" * 5000})["result"] != 0, "oversized outgoing command rejected")
        before = len(h.events("host"))
        h.ask("client3", "raw", data={"type": "command", "data": {"large": "z" * 6000}})
        h.wait("host", "network_error", lambda e: "bound" in e["reason"], after=before)
        h.check(True, "incoming byte bound checked before decoding")
        pcm = "00800000ff7f"
        before = len(h.events("host"))
        h.check(h.ask("client1", "voice", pcm=pcm, radio=False)["result"] == 0, "synthetic proximity PCM uplink accepted")
        got = h.wait("host", "uplink", after=before)
        h.check(got["peer"] == peer_for["client1"] and got["pcm"] == pcm and not got["radio"], "voice uplink has authenticated sender")
        time.sleep(0.2)
        h.check(not any(e["event"] in ("playback", "uplink") for label in clients for e in h.events(label)), "uplink never leaks before host audience authorization")
        h.check(h.ask("host", "route", source=peer_for["client1"], recipients=[1, peer_for["client2"], peer_for["client2"], peer_for["client1"]], pcm=pcm, radio=False)["result"] == 0, "host proximity audience with duplicate/self suppression")
        for label in ["host", "client2"]:
            got = h.wait(label, "playback")
            h.check(got["result"] == 0 and got["pcm"] == pcm and not got["microphone"], label + " real generator playback, no microphone")
        time.sleep(0.2)
        h.check(not any(e["event"] == "playback" for label in clients if label != "client2" for e in h.events(label)), "sender and excluded peers never hear proximity relay")
        h.check(not any(e["event"] == "uplink" for e in h.events("client2")), "voice_received is host-only uplink, clients get playback signal")
        h.check(h.ask("client2", "route", source=peer_for["client1"], recipients=[peer_for["client3"]], pcm=pcm, radio=True)["result"] != 0, "client cannot authorize relays")
        before = len(h.events("host"))
        h.ask("client1", "voice", pcm=pcm, radio=True)
        h.wait("host", "uplink", lambda e: e["radio"], after=before)
        h.ask("host", "route", source=peer_for["client1"], recipients=[peer_for["client7"]], pcm=pcm, radio=True)
        h.check(h.wait("client7", "playback")["radio"], "host-authorized radio reaches selected listener")
        h.check(h.ask("client1", "voice", pcm="00", radio=False)["result"] != 0, "odd PCM blocked")
        h.check(h.ask("host", "route", source=peer_for["client1"], recipients=[2147483646], pcm=pcm, radio=False)["result"] != 0, "unauthenticated voice recipient blocked")
        time.sleep(1.05)
        before = len(h.events("host"))
        h.ask("client4", "flood", count=300, batch="burst")
        h.wait("host", "network_error", lambda e: "rate" in e["reason"], after=before)
        time.sleep(0.5)
        accepted = [e for e in h.events("host")[before:] if e["event"] == "command" and e["data"].get("batch") == "burst"]
        h.check(0 < len(accepted) <= 180, "sender flood bounded across at most two second windows")
        h.ask("client5", "submit", data={"action": "independent_sender"})
        h.wait("host", "command", lambda e: e["data"].get("action") == "independent_sender")
        h.check(True, "one sender quota never blocks another player")
        time.sleep(1.05)
        h.ask("client4", "submit", data={"action": "quota_recovered"})
        h.wait("host", "command", lambda e: e["data"].get("action") == "quota_recovered")
        h.check(True, "command quota recovers next time window")
        initial_body = host["bodies"][identities["client1"]]
        before = len(h.events("host"))
        h.ask("client1", "close")
        got = h.wait("host", "left", lambda e: e["identity"] == identities["client1"], after=before)
        h.check(got["remains"] and h.status("host")["bodies"][identities["client1"]] == initial_body, "disconnect preserves root-owned body and health")
        h.stop("client1")
        h.start("fresh_slot")
        h.wait("fresh_slot", "closed")
        h.check(not h.status("fresh_slot")["active"] and len(h.status("host")["peers"]) == 7, "disconnected survivor keeps campaign slot; ninth persistent identity rejected")
        h.stop("fresh_slot")
        h.start("forged", "forged")
        h.wait("forged", "closed")
        h.check(not h.status("forged")["active"] and len(h.status("host")["peers"]) == 7, "identity with wrong reconnect token denied")
        h.stop("forged")
        before = len(h.events("host"))
        h.start("reconnected", "reconnect")
        h.wait("reconnected", "identity")
        restored = h.wait("host", "joined", lambda e: e["identity"] == identities["client1"], after=before)
        h.check(restored["body"] == initial_body["instance"] and len(h.status("host")["peers"]) == 8, "new process reclaims same survivor with saved token, no duplicate body")
        h.check(h.wait("reconnected", "identity")["identity"] == identities["client1"], "persistent identity preserved")
        h.start("duplicate", "reconnect")
        h.wait("duplicate", "closed", timeout=12)
        h.check(not h.status("duplicate")["active"], "same survivor cannot connect twice")
        h.stop("duplicate")
        current = clients[1:] + ["reconnected"]
        before = {label: len(h.events(label)) for label in current}
        h.ask("host", "close")
        for label in current:
            h.wait(label, "closed", after=before[label])
            h.check(not h.status(label)["active"], label + " closes when host ends session, no migration")
        for label in current:
            h.stop(label)
        time.sleep(0.3)
        h.stop("host")
    except (RuntimeError, OSError, subprocess.SubprocessError) as exc:
        error = str(exc)
        if not any(not check["passed"] for check in h.checks):
            h.checks.append(dict(name=error, passed=False))
        print("FAIL", error, flush=True)
    finally:
        h.cleanup()
        for label, (path, _) in h.logs.items():
            if bad_log(path.read_text(encoding="utf-8", errors="replace")):
                error = error or f"Godot error in {path}"
        if error and not any(not check["passed"] for check in h.checks):
            h.checks.append(dict(name=error, passed=False))
        report = dict(passed=sum(c["passed"] for c in h.checks), failed=sum(not c["passed"] for c in h.checks), error=error, checks=h.checks, evidence=evidence, bind="127.0.0.1", port=h.port, microphone_started=False, scope="transport and synthetic audio, not world gameplay")
        (target / "integration-summary.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"NETWORK RESULT {report['passed']} passed {report['failed']} failed", flush=True)
    return 1 if error or not h.checks or not evidence else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (subprocess.TimeoutExpired, RuntimeError) as exc:
        print("FAIL", exc)
        sys.exit(1)
