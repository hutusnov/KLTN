"""Demonstrate existing offline CLI with synthetic data; no cluster access."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile

from netpolguard.cli import main

ROOT = Path(__file__).resolve().parents[1]
tam_path = ROOT / "examples/tam/minimal.yaml"
base = json.loads((ROOT / "examples/oam/match.json").read_text(encoding="utf-8"))
cases = [("match", deepcopy(base), 0)]
drift = deepcopy(base)
for attempt in drift["attempts"]:
    attempt["outcome"] = "timeout" if attempt["probeId"] == "probe-1" else "connected"
    attempt["reason"] = "Synthetic demonstration outcome, not a runtime measurement"
cases.append(("under-and-over-permission", drift, 1))
missing = deepcopy(base)
missing["attempts"].pop(0)
cases.append(("missing-attempt", missing, 3))
invalid = deepcopy(base)
invalid["metadata"]["tamSha256"] = "0" * 64
cases.append(("wrong-tam-hash", invalid, 2))

print("OFFLINE DEMO: synthetic observations; no Kubernetes connectivity measured.")
with tempfile.TemporaryDirectory(prefix="netpolguard-demo-") as folder:
    for name, oam, expected in cases:
        path = Path(folder) / f"{name}.json"
        path.write_text(json.dumps(oam), encoding="utf-8")
        print(f"\nCASE: {name}")
        actual = main(["diff", "--tam", str(tam_path), "--oam", str(path), "--format", "markdown"])
        print(f"CLI exit code: {actual}; expected: {expected}")
        if actual != expected:
            raise SystemExit(f"Unexpected result for {name}")
