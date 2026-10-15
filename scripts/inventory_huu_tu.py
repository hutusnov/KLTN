"""Read-only handoff inventory and source comparison; writes a new evidence folder."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    source, project, output = (p.resolve() for p in (args.source, args.project, args.output))
    if not source.is_dir():
        parser.error("Source directory does not exist")
    if output == source or source in output.parents:
        parser.error("Evidence must be outside the imported handoff")
    rows, seen = [], {}
    for path in sorted(source.rglob("*")):
        if not path.is_file():
            continue
        data = path.read_bytes()
        relative = path.relative_to(source)
        digest = hashlib.sha256(data).hexdigest()
        row = {"path": relative.as_posix(), "bytes": len(data), "sha256": digest}
        if digest in seen:
            row["duplicateOf"] = seen[digest]
        else:
            seen[digest] = relative.as_posix()
        other = project / relative
        row["projectComparison"] = "missing"
        if other.is_file():
            current = other.read_bytes()
            row["projectComparison"] = "identical-bytes" if current == data else "different"
            if path.suffix in {".py", ".md", ".json", ".yaml", ".txt", ".lock"}:
                try:
                    normalize = lambda b: b.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
                    row["equalNormalizedText"] = normalize(data) == normalize(current)
                except UnicodeDecodeError:
                    row["equalNormalizedText"] = None
        rows.append(row)
    summary = {
        "createdAtUtc": datetime.now(timezone.utc).isoformat(),
        "source": str(source), "project": str(project),
        "fileCount": len(rows), "uniqueByteContents": len(seen),
        "extensions": dict(sorted(Counter(Path(r["path"]).suffix for r in rows).items())),
        "missingHandoffPaths": [p for p in ("README.md", "pyproject.toml", "examples/changes", "examples/planner", "results") if not (source / p).exists()],
        "scope": "Filesystem inventory and text comparison only; no tests or runtime probes executed.",
    }
    output.mkdir(parents=True, exist_ok=False)
    for name, value in (("inventory.json", rows), ("summary.json", summary)):
        with (output / name).open("x", encoding="utf-8") as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
    print(json.dumps(summary, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
