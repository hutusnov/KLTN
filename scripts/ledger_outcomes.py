"""Compare target resolution, collateral drift and live evidence on frozen Ledger cases."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "docs/experiments"


def read(name):
    return json.loads((ROOT / f"ledger-{name}.json").read_text(encoding="utf-8"))


def verified(data, target):
    stages = data["stages"]
    for stage in ("open", "baseline", "reference", "patched", "rollback", "restore"):
        labels = stages[stage]["labels"]
        bad = {key: value for key, value in labels.items() if value != "match"}
        expected = {target: stages["reference"]["labels"][target]} if stage in ("reference", "rollback") else {}
        if len(labels) != 12 or set(labels) != set(stages["baseline"]["labels"]) or bad != expected:
            raise ValueError(stage)
    if stages["reference"]["labels"][target] not in ("over-permission", "under-permission"):
        raise ValueError("Missing fault")
    if data["apiAccepted"] is not True or data["verifiedInTam"] is not True or data["drift"]:
        raise ValueError("Runtime evidence inconsistent")
    return True


def report():
    rows = []
    live = read("retrieval-wsl")
    variants = read("retrieval")["rows"]
    for case, base in read("rule-static")["cases"].items():
        target = base["target"]
        rule = read("rule-51629531285")["cases"][case]["verification"]
        original = read("qwen")["cases"][case]
        if rule["afterSha256"] != base["snapshot"]["afterSha256"] or original["request"] != base["inputs"]["request"]:
            raise ValueError("Input or patch mismatch")
        for method in ("rule", "qwen", "focus", "retrieval"):
            proof = None
            if method == "rule":
                drift = base["npguardAfter"]
                proof = rule
            elif method == "qwen":
                drift = original["staticDrift"]
            else:
                row, = [r for r in variants if r["mode"] == method and r["case"] == case]
                drift = row["staticDrift"]
                if method == "retrieval" and live["case"] == case:
                    if live["responseSha256"] != row["response"] or not row["screenPassed"]:
                        raise ValueError("Retrieval response mismatch")
                    proof = live["verification"]
            if drift and proof:
                raise ValueError("Unexpected deployment")
            key = "ledger/" + target
            rows.append(dict(case=case, method=method, target=target, targetResolvedStatic=key not in drift,
                             newStaticDrift={k: v for k, v in drift.items() if k != key},
                             cleanStatic=not drift, verifiedRuntime=verified(proof, target) if proof else None))
    return rows


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
