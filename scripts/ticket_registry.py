"""Check the pinned Train Ticket manifest digests on Docker Hub without pulling layers."""
import argparse
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from scripts.prepare_s2 import ROOT, check, read, save

ACCEPT = ", ".join(("application/vnd.oci.image.index.v1+json",
                    "application/vnd.oci.image.manifest.v1+json",
                    "application/vnd.docker.distribution.manifest.list.v2+json",
                    "application/vnd.docker.distribution.manifest.v2+json"))


def images():
    manifest = read(ROOT / "applications/train-ticket/generated/app.json")
    return sorted({c["image"] for x in manifest["items"] if x["kind"] == "Deployment"
                   for spec in [x["spec"]["template"]["spec"]]
                   for c in spec.get("initContainers", []) + spec["containers"]})


def inspect(image):
    match = re.fullmatch(r"((?:codewisdom/)?[a-z0-9-]+):[\w.-]+@(sha256:[a-f0-9]{64})", image)
    check(match, "Unexpected registry or unpinned image")
    repo, sha = match.groups()
    if "/" not in repo:
        repo = "library/" + repo
    phase = "token"
    result = dict(image=image, confirmed=False)
    try:
        with urlopen("https://auth.docker.io/token?service=registry.docker.io&scope=repository:"
                     + repo + ":pull", timeout=15) as response:
            token = json.load(response)["token"]
        phase = "manifest"
        req = Request("https://registry-1.docker.io/v2/" + repo + "/manifests/" + sha,
                      method="HEAD", headers={"Authorization": "Bearer " + token, "Accept": ACCEPT})
        with urlopen(req, timeout=15) as response:
            actual = response.headers.get("Docker-Content-Digest")
            media = response.headers.get_content_type()
            result.update(status=response.status, digest=actual, media=media,
                          confirmed=response.status == 200 and actual == sha and media in ACCEPT.split(", "))
    except HTTPError as exc:
        result.update(status=exc.code, phase=phase)
    except (OSError, ValueError, KeyError) as exc:
        result.update(error=type(exc).__name__, phase=phase)
    result["at"] = datetime.now(timezone.utc).isoformat()
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--retry", type=Path)
    args = parser.parse_args()
    output = args.output
    targets = images()
    if args.retry:
        previous = read(args.retry)["rows"]
        check([r["image"] for r in previous] == targets, "Expected a full previous run")
        targets = [r["image"] for r in previous if not r["confirmed"]]
        check(targets, "Nothing to retry")
    check(not output.exists(), "Use a new path")
    with ThreadPoolExecutor(max_workers=3) as pool:
        rows = list(pool.map(inspect, targets))
    save(output, dict(runtimeExecuted=False, method="HEAD", rows=rows))
    print(sum(r["confirmed"] for r in rows), "/", len(rows))
    sys.exit(int(not all(r["confirmed"] for r in rows)))
