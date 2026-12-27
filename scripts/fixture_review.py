"""Build a local review for the four isolated fixtures. No GitHub requests."""
import argparse
from contextlib import chdir
import json
from pathlib import Path
import subprocess

import yaml

from scripts.gemini_review import PINS, check, digest, prepare, read, verified

PREFIX = "tests/fixtures/rq3-review-only/"


def git(*args):
    return subprocess.check_output(["git", *args], timeout=30).decode("utf8").strip()


def build(tree, trials, output, base, head):
    paths = {case: PREFIX + case + ".yaml" for case in PINS}
    with chdir(tree):
        check(git("rev-parse", "HEAD") == head and git("rev-parse", "HEAD^") == base,
              "Expected a single fixture commit")
        changes = git("diff", "--name-status", base, head).splitlines()
        check(sorted(changes) == sorted("A\t" + p for p in paths.values()), "Unexpected diff")
    output.mkdir()
    comments = []
    for case, path in paths.items():
        pin = PINS[case]
        ev = verified(trials / (case + "-" + pin["patch"]), case)
        folder = output / case
        with chdir(tree):
            prepare(head, path, *ev, folder, base=base)
            lines = git("show", head + ":" + path).splitlines()
        meta = read(folder / "review.json")
        text = (folder / "suggestion.md").read_text(encoding="utf8")
        start, end = meta["startLine"], meta["endLine"]
        check(meta["mergeBase"] == base and 1 <= start < end <= len(lines), "Range")
        lines[start-1:end] = text.splitlines()[1:-1]
        check(digest(yaml.safe_load("\n".join(lines))) == pin["patch"], "Patch differs")
        relation, = [r for r in ev[0]["relations"] if r["id"] == pin["target"]]
        action = {"allow": "Cho phép", "deny": "Từ chối"}[relation["expected"]]
        note = (f"{action} kết nối từ `{relation['source']}` tới `{relation['destination']}` "
                f"qua {relation['protocol']} {relation['port']} theo `{pin['target']}`.")
        comments.append(dict(path=path, start_line=start, line=end, start_side="RIGHT",
                             side="RIGHT", body=note + "\n\n" + text))
        print(case, start, end, pin["patch"][:12])
    review = dict(commit_id=head, comments=comments, event="COMMENT",
                  body="Bốn tình huống độc lập trên Ledger và Relay. Mỗi đề xuất đã được "
                       "kiểm chứng trong phạm vi TAM tương ứng. Chỉ dùng để duyệt mã, "
                       "không triển khai chung các tệp hoặc hợp nhất nhánh thử.")
    (output / "review.json").write_text(json.dumps(review, ensure_ascii=False, indent=2),
                                        encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("tree", "trials", "output"):
        parser.add_argument(key, type=Path)
    parser.add_argument("base")
    parser.add_argument("head")
    args = parser.parse_args()
    build(args.tree.resolve(), args.trials.resolve(), args.output.resolve(), args.base, args.head)
