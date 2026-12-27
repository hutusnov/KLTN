"""Prepare a local, human-reviewed GitHub suggestion. Never post or apply it."""
import argparse
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

import yaml

from ..documents import load_document
from .core import digest, require, validate_proposal


def render(tam, proposal, verification, source):
    before, after = validate_proposal(proposal, tam)
    checks = ("accepted", "humanReviewRequired", "apiAccepted", "targetFixed", "completeEvidence",
              "allIntentRestored", "restored", "restoredStateProbed", "restoredStateMatches")
    require(all(verification.get(k) is True for k in checks)
            and verification.get("status") == "verified-suggestion"
            and verification.get("newDrift") == [] and verification.get("exitCode") == 0,
            "Verification or rollback incomplete")
    require(verification.get("proposalSha256") == digest(proposal)
            and verification.get("tamSha256") == proposal["tamSha256"]
            and verification.get("candidateSha256") == proposal["afterSha256"]
            and verification.get("targetRelationId") == proposal["targetRelationId"],
            "Verification does not match inputs")
    require(b"#" not in source and b"\x00" not in source, "Review comments or binary content manually")
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "policy.yaml"
        path.write_bytes(source)
        require(load_document(path) == before, "Source differs or contains additional metadata")
    replacement = yaml.safe_dump(after, allow_unicode=True, sort_keys=False)
    require("```" not in replacement and yaml.safe_load(replacement) == after, "Unsafe suggestion")
    return "```suggestion\n" + replacement + "```\n"


def inline_range(source, replacement, diff):
    """Use one visible right-side hunk, preserving unchanged YAML outside it."""
    old = source.splitlines(keepends=True)
    new = replacement.splitlines(keepends=True)
    require(old and new and old != new, "Expected changed policy")
    left = 0
    while left < min(len(old), len(new)) and old[left] == new[left]:
        left += 1
    tail = 0
    while tail < min(len(old), len(new)) - left and old[-1-tail] == new[-1-tail]:
        tail += 1
    # Insertions and deletions need a retained line to anchor a suggestion.
    if left + tail == min(len(old), len(new)):
        if left:
            left -= 1
        else:
            tail -= 1
    start, end = left + 1, len(old) - tail
    hunks = re.findall(r"^@@ -[0-9]+(?:,[0-9]+)? [+]([0-9]+)(?:,([0-9]+))? @@", diff, re.M)
    require(any(int(a) <= start <= end < int(a) + int(n or 1) for a, n in hunks),
            "Suggestion outside one visible hunk")
    lines = new[left:len(new)-tail]
    require(old[:left] + lines + old[end:] == new and lines[-1].endswith("\n"),
            "Cannot reproduce verified YAML")
    return start, end, "".join(lines)


def prepare(commit, filename, tam, proposal, verification, output, *, review_tam=None, base=None):
    require(re.fullmatch("[a-f0-9]{40}", commit), "Expected reviewed commit SHA")
    require(re.fullmatch(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*\.ya?ml", filename)
            and not set(filename.split("/")).intersection({".", ".."}), "Expected repository YAML path")
    def git(*args):
        return subprocess.check_output(["git", *args], timeout=15)
    require(git("rev-parse", "HEAD").decode().strip() == commit, "Checkout differs from reviewed commit")
    entry = git("ls-tree", commit, "--", filename)
    require(entry.startswith(b"100644 blob ") and entry.count(b"\n") == 1, "Expected one regular file")
    source = git("show", commit + ":" + filename)
    text = render(tam, proposal, verification, source)
    meta = dict(commit=commit, path=filename, startLine=1, endLine=len(source.splitlines()),
                proposalSha256=digest(proposal), humanReviewRequired=True, posted=False)
    meta["measuredTamSha256"] = proposal["tamSha256"]
    meta["scopeReview"] = None
    if review_tam is not None:
        from .screen import review_scope
        meta["scopeReview"] = review_scope(tam, review_tam, proposal["after"])
    blocked = bool(meta["scopeReview"] and meta["scopeReview"]["additionalReviewRequired"])
    meta["status"] = "additional-review-required" if blocked else "local-suggestion"
    if base is not None and not blocked:
        require(re.fullmatch("[a-f0-9]{40}", base), "Expected base SHA")
        ancestor = git("merge-base", base, commit).decode().strip()
        diff = git("diff", "--no-ext-diff", "--no-textconv", "--no-color", "--unified=3",
                   ancestor, commit, "--", filename).decode("utf8")
        policy = text.removeprefix("```suggestion\n").removesuffix("```\n")
        start, end, fragment = inline_range(source.decode("utf8").replace("\r\n", "\n"),
                                            policy, diff)
        meta.update(base=base, mergeBase=ancestor, startLine=start, endLine=end, side="RIGHT")
        text = "```suggestion\n" + fragment + "```\n"
    output.mkdir()
    (output / "review.json").write_text(json.dumps(meta, indent=2)+"\n", encoding="utf8")
    require(not blocked, "Unmeasured relations at selected destinations. See review.json")
    (output / "suggestion.md").write_text(text, encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("commit", "path", "tam", "proposal", "verification", "output"):
        parser.add_argument("--" + arg, required=True)
    parser.add_argument("--base", help="Restrict to one hunk relative to a PR base SHA")
    parser.add_argument("--review-tam", help="Check for unmeasured relations in a wider TAM")
    args = parser.parse_args()
    try:
        wider = load_document(args.review_tam) if args.review_tam is not None else None
        require(args.review_tam is None or isinstance(wider, dict), "Invalid review TAM")
        prepare(args.commit, args.path, load_document(args.tam), load_document(args.proposal),
                load_document(args.verification), Path(args.output),
                review_tam=wider, base=args.base)
    except (ValueError, OSError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        parser.error(str(exc))
