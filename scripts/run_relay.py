"""Run one frozen Relay case only in an explicitly configured disposable kind cluster."""
from pathlib import Path
import sys
import time

from scripts.relay_holdout import freeze, generate
from scripts.run_synthetic_lab import Trial, CONFIG, steps, read, check, save


def prepare(case, folder):
    pin = Path(__file__).resolve().parents[1] / "research-design/relay-holdout.json"
    check(read(pin) == freeze(), "Relay inputs changed")
    data = dict(generate())[case]
    sequence = list(steps(data))
    folder.mkdir()
    for name, obj in data.items():
        save(folder / (name + ".json"), obj)
    save(folder / "sequence.json", sequence)
    return data, sequence


if __name__ == "__main__":
    case, out, commit, kubeconfig = sys.argv[1:]
    folder = Path(out)
    data, sequence = prepare(case, folder)
    first = case == "lost-port"
    save(folder / "run.json", dict(commit=commit, started=time.time(), config=CONFIG,
                                   case=case, selectedFirst=first))
    Trial(folder, data, Path(kubeconfig).resolve(strict=True)).execute(sequence, selected_first=first)
