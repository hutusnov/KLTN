"""Cross-check the four frozen remediation cases. Reused patches count once per case."""
import json
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1] / "docs/experiments"
TARGETS = {
    "port-union": ("reader-journal-8112", "over-permission", 12),
    "peer-intersection": ("publisher-vault-8112", "under-permission", 12),
    "extra-peer": ("link-08", "over-permission", 9),
    "lost-port": ("link-06", "under-permission", 9),
}
STAGES = {"open", "baseline", "reference", "patched", "rollback", "restore"}


def read(name):
    return json.loads((DOCS / (name + ".json")).read_bytes())


def require(ok, message):
    if not ok:
        raise ValueError(message)


def validate(record, patch):
    case = record["case"]
    target, direction, count = TARGETS[case]
    v = record["verification"]
    require(v["afterSha256"] == patch and len(patch) == 64, "Patch mismatch")
    require(v["apiAccepted"] is True and v["verifiedInTam"] is True and
            v["humanReviewRequired"] is True and v["drift"] == {}, "Verification flags")
    require(set(v["stages"]) == STAGES, "Incomplete stages")
    scope = set(v["stages"]["baseline"]["labels"])
    require(len(scope) == count and target in scope, "Unexpected scope")
    for stage, result in v["stages"].items():
        expected = dict.fromkeys(scope, "match")
        if stage in ("reference", "rollback"):
            expected[target] = direction
        require(result["attempts"] == count and result["labels"] == expected, stage)


def summarize():
    methods = ("rule", "qwen", "retrieval", "coder", "gemini")
    rows = {method: {} for method in methods}
    ledger = read("ledger-outcomes")
    rules = read("ledger-rule-51629531285")["cases"]
    retrieved = read("ledger-retrieval-wsl")
    relay = read("relay-local")["cases"]
    coder = read("coder-transfer")["cases"]
    pins = read("gemini-pins")
    gemini = read("gemini-verified")
    tested = read("relay-verified")
    require(len(gemini) == 4 and set(coder) == set(pins) == set(TARGETS), "Case coverage")
    for case, (target, _, count) in TARGETS.items():
        pin = pins[case]
        cloud, = [x for x in gemini if x["case"] == case]
        require(pin["target"] == target and cloud["inputSha256"] == pin["key"], "Input")
        validate(cloud, pin["patch"])
        rows["gemini"][case] = pin["patch"]
        item = coder[case]
        require(item["snapshot"]["target"] == target and item["passed"] is False and
                item["runtimeVerified"] is None and item["snapshot"]["newAlerts"], "Coder")
        rows["coder"][case] = None
        for method in ("rule", "qwen", "retrieval"):
            if count == 12:
                row, = [x for x in ledger if x["case"] == case and x["method"] == method]
                require(row["target"] == target, "Ledger target")
                passed = row["cleanStatic"]
                require(row["verifiedRuntime"] is (True if passed else None), "Ledger outcome")
                if passed:
                    record = rules[case] if method == "rule" else retrieved
                    require(record["case"] == case and
                            (method == "rule" or method == record["method"]), "Ledger source")
                    if method == "rule":
                        patch = read("ledger-rule-static")["cases"][case]["snapshot"]["afterSha256"]
                    else:
                        source, = [x for x in read("ledger-retrieval")["rows"]
                                   if x["case"] == case and x["mode"] == method]
                        require(source["response"] == record["responseSha256"], "Response")
                        patch = record["verification"]["afterSha256"]
            else:
                mode = "original" if method == "qwen" else method
                candidate = relay[case][mode]
                require(candidate["target"] == target, "Relay target")
                passed = candidate["passed"]
                matches = [x for x in tested if x["case"] == case and mode in x["modes"]]
                require(len(matches) == int(passed), "Relay coverage")
                if passed:
                    record, = matches
                    patch = candidate["afterSha256"]
            if passed:
                validate(record, patch)
            rows[method][case] = patch if passed else None
    result = {}
    for method, values in rows.items():
        accepted = sum(v is not None for v in values.values())
        result[method] = dict(candidates=len(values), screenedOut=len(values)-accepted,
                              submitted=accepted, apiAccepted=accepted,
                              acceptanceAmongSubmitted=1 if accepted else None,
                              verified=accepted, verifiedRate=accepted/len(values),
                              patchByCase=values)
    return result


if __name__ == "__main__":
    print(json.dumps(summarize(), indent=2))
