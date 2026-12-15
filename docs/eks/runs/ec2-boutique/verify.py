"""Verify the compact EC2 comparison, optionally rebuilding it from local reports."""
import argparse
import hashlib
import json
import tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
BLOCK = "rq-scale-small-20261212-01"
APP = "online-boutique"
CASES = {"extra-peer": 6, "peer-mismatch": 7, "equivalent-peer": 17}
PHASES = ("baselineBefore", "mutation", "baselineAfter")


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def extract(root):
    d = root / BLOCK
    out = d / "out"
    with tarfile.open(d / "input.tgz") as archive:
        inputs = {k: archive.extractfile(APP + "/" + k).read() for k in
                  ("app.json", "baseline.json", "control-policies.json", "controls.json", "tam.json")}
    require(json.loads(inputs["app.json"]) == json.loads((out / (APP+"-app.json")).read_bytes()), APP)
    tam = json.loads(inputs["tam.json"])["relations"]
    schedule = json.loads((out / "schedule.json").read_bytes())
    reports = {}
    for name, i in CASES.items():
        row = schedule[i]
        require((row["application"], row["case"], row["round"]) == (APP, name, 1), name)
        policy = json.loads((out / f"case{i:02}/policy.json").read_bytes())
        require(policy["metadata"]["name"] == "app-adservice", name)
        entry = {"from": policy["spec"]["ingress"][0]["from"]}
        for phase, path in zip(PHASES, (f"case{i-1:02}/restored", f"case{i:02}/full-matrix", f"case{i:02}/restored")):
            raw = (out / path / APP / "report.json").read_bytes()
            report = json.loads(raw)
            require(report["runtimeStatus"] == "complete" and report["strategy"] == "full-matrix", path)
            obs = {}
            for r in report["relations"]:
                probe, = r["probes"]
                require((probe["observed"], probe["reason"]) in
                        (("allow", "consistent_success"), ("deny", "controlled_tcp_timeout")), path)
                obs[r["relationId"]] = probe["observed"]
            require(len(obs) == len(report["relations"]) == 27, path)
            entry[phase] = dict(path=path, sha256=digest(raw), observed=obs)
        reports[name] = entry
    return dict(block=BLOCK, inputs={k: digest(v) for k, v in inputs.items()}, tam=tam, cases=reports)


def verify(data, eks):
    require(data["block"] == BLOCK and set(data["cases"]) == set(CASES), BLOCK)
    require(set(data["inputs"]) == {"app.json","baseline.json","control-policies.json","controls.json","tam.json"}, "inputs")
    for k, v in data["inputs"].items():
        require(v == eks["inputs"]["inputs/" + k], k)
    expected = {r["id"]: r["expected"] for r in data["tam"]}
    require(len(expected) == len(data["tam"]) == 27 and set(expected.values()) == {"allow", "deny"}, "TAM")
    reference = {c["case"]: c for c in eks["cases"]}
    for name, i in CASES.items():
        for phase, path in zip(PHASES, (f"case{i-1:02}/restored", f"case{i:02}/full-matrix", f"case{i:02}/restored")):
            item = data["cases"][name][phase]
            obs = item["observed"]
            require(item["path"] == path and obs.keys() == expected.keys() and set(obs.values()) <= {"allow","deny"}, path)
            drift = {k: "over-permission" if v == "allow" else "under-permission"
                     for k, v in obs.items() if v != expected[k]}
            require(drift == reference[name][phase]["drift"], (name, phase, drift))
            print(name, phase, drift)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", type=Path)
    args = parser.parse_args()
    data = json.loads((HERE / "observations.json").read_bytes())
    if args.results:
        require(extract(args.results) == data, "Raw reports differ")
    verify(data, json.loads((HERE.parent / "e1-20261214144050-online-boutique-1.json").read_bytes()))
