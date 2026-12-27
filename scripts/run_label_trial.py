"""Run the Pod-only label counterexample in the isolated synthetic kind lab."""
from copy import deepcopy
from pathlib import Path
import subprocess
import sys
import time

from scripts.audit_s2_pair import replay_guard
from scripts.run_synthetic_lab import Trial, CONFIG, steps, check, read, save
from scripts.s2_injected_labels import fixture
from scripts.synthetic_lab import generate


def inputs(split):
    files = dict(generate(split))["unchanged"]
    tam, _, policy, plans = fixture(split)
    check(tam == files["tam"] and not plans[0], "Unexpected baseline")
    files["after"] = deepcopy(files["before"])
    files["after"]["items"].append(policy)
    files["static_labels"] = {r["id"]: "over-permission" if r["id"] in
                              ("client-beta-81", "guest-beta-81") else "match" for r in tam["relations"]}
    return files


class LabelTrial(Trial):
    def probe(self, step):
        result = super().probe(step)
        stage = step["stage"]
        path = self.root / stage / "synthetic"
        data = read(path / "evidence.json")
        if stage == "open":
            pod, = data["originalInventory"]["beta"]
            ns = pod["namespace"]
            check(ns in self.owned and self.kube("get", "ns", ns)["metadata"]["uid"] == self.owned[ns], ns)
            meta = self.kube("get", "pod", pod["name"], "-n", ns)["metadata"]
            check(meta["uid"] == pod["uid"] and "injected" not in meta["labels"], "Unexpected beta")
            self.beta = meta["uid"]
            labeled = self.kube("label", "pod", pod["name"], "-n", ns, "injected=yes",
                                "--resource-version=" + meta["resourceVersion"])
            save(self.root / "beta.json", labeled)
        elif stage == "selected":
            command = read(path.parent / "command.json")
            dest = self.root / "guard"
            command[command.index("--output") + 1] = str(dest)
            command.append("--check-empty-scope")
            save(self.root / "guard-command.json", command)
            with (self.root / "guard.log").open("x") as log:
                code = subprocess.call(command, stdout=log, stderr=subprocess.STDOUT)
            check(code == 3, "Expected inconclusive exit")
            guard = read(dest / "evidence.json")
            mode, missing = replay_guard(self.files["tam"], self.files["before"]["items"],
                                         self.files["after"]["items"], set(), guard)
            check(mode == "emptyScopeChecked" and len(missing) == 4 and not guard.get("samples"), mode)
            check(guard["emptyScopeInventory"] == read(self.root / "reference/synthetic/evidence.json")
                  ["originalInventory"], "Guard observed different Pods")
        else:
            beta, = data["originalInventory"]["beta"]
            check(beta["uid"] == self.beta and beta["labels"]["injected"] == "yes", "Beta changed")
        return result


if __name__ == "__main__":
    layout, output, config = sys.argv[1:]
    check(layout in ("single", "split"), layout)
    root = Path(output)
    files = inputs(layout == "split")
    sequence = list(steps(files))
    root.mkdir()
    for name, obj in files.items():
        save(root / (name + ".json"), obj)
    save(root / "sequence.json", sequence)
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    save(root / "run.json", dict(commit=sha, started=time.time(), config=CONFIG))
    LabelTrial(root, files, Path(config).resolve(strict=True)).execute(sequence)
