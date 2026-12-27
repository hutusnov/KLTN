"""Sensitivity of elapsed command time to the mix of the three measured confirmation cases."""
from math import isfinite
from pathlib import Path
from statistics import mean
import sys
from tempfile import TemporaryDirectory

from scripts.replay_ticket_series import SHA, unpack
from scripts.replay_ticket_confirmation import paired, check, read, save
from scripts.ticket_groups import DOCS

CONTROLS = ("equivalent-peer", "price-equivalent")
FAULT = "price-wide"


def sensitivity(cases):
    check(set(cases) == {*CONTROLS, FAULT}, "Expected two controls and one fault")
    costs = {}
    for name, row in cases.items():
        control = name in CONTROLS
        d = row["decision"]
        check(d["confirmed"] is control and d["selectedExitCode"] == (3 if control else 1)
              and d["exitCode"] == (0 if control else 1), "Unexpected decision")
        costs[name] = {}
        for unit, a, b in (("seconds", row["referenceSeconds"], row["gateSeconds"]),
                           ("attempts", row["attempts"]["reference"], row["gateAttempts"])):
            check(all(isfinite(x) and x > 0 for x in (a, b)), "Invalid measurement")
            costs[name][unit] = a - b
    return costs


def scenario(costs):
    results = {}
    for unit in ("seconds", "attempts"):
        gain = costs[FAULT][unit]
        losses = {name: -costs[name][unit] for name in CONTROLS}
        check(gain > 0 and all(x > 0 for x in losses.values()), "Expected opposing effects")
        loss = mean(losses.values())
        results[unit] = dict(faultSaving=gain, controlPenalty=losses,
                             equalControlBreakEvenPct=100 * loss / (gain + loss),
                             byControlBreakEvenPct={k: 100 * v / (gain + v) for k, v in losses.items()},
                             netAtObservedMix=(gain - sum(losses.values())) / 3)
    return results


def analyze(data):
    orders = {key: sensitivity(data[key]["cases"]) for key in ("selectedFirst", "referenceFirst")}
    avg = {name: {unit: mean(order[name][unit] for order in orders.values())
                  for unit in ("seconds", "attempts")} for name in (FAULT, *CONTROLS)}
    result = scenario(avg)
    for unit, field in (("seconds", "Seconds"), ("attempts", "Attempts")):
        total = data["totals"]["reference" + field] - data["totals"]["gate" + field]
        check(abs(result[unit]["netAtObservedMix"] * 6 - total) < 1e-6, "Totals disagree")
    return dict(equalOrderWeights=result, byOrder={k: scenario(v) for k, v in orders.items()})


if __name__ == "__main__":
    archive, output = map(Path, sys.argv[1:])
    check(not output.exists(), "Fresh output required")
    with TemporaryDirectory() as tmp:
        unpack(archive, Path(tmp), SHA)
        data = paired(Path(tmp))
        check(data == read(DOCS / "ticket-confirmation-orders.json"), "Replay mismatch")
        save(output, analyze(data))
