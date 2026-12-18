"""Measure pinned registry descriptors for the Linux amd64 lab, without layer downloads."""
import hashlib
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from scripts.ticket_registry import ACCEPT, check, images, save


class PublicRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check(urlsplit(newurl).scheme == "https", "Insecure redirect")
        redirected = super().redirect_request(req, fp, code, msg, headers, newurl)
        if redirected:
            redirected.remove_header("Authorization")
        return redirected


def verify(raw, digest):
    check("sha256:" + hashlib.sha256(raw).hexdigest() == digest, "Descriptor mismatch")
    return json.loads(raw)


def collect(image, cache, *, offline=False):
    repo, sha = image.split("@")
    repo = repo.split(":")[0]
    if "/" not in repo:
        repo = "library/" + repo
    check(re.fullmatch(r"(codewisdom|library)/[a-z0-9-]+", repo), "Unknown repository")
    opener = build_opener(PublicRedirect)
    token = None

    def fetch(kind, digest):
        nonlocal token
        check(re.fullmatch("sha256:[0-9a-f]{64}", digest), "Invalid digest")
        file = cache / digest[7:]
        if file.exists():
            return verify(file.read_bytes(), digest)
        check(not offline, "Missing cached descriptor")
        if not token:
            with opener.open("https://auth.docker.io/token?service=registry.docker.io&scope=repository:"
                             + repo + ":pull", timeout=18) as response:
                token = json.load(response)["token"]
        req = Request(f"https://registry-1.docker.io/v2/{repo}/{kind}/{digest}")
        req.add_unredirected_header("Authorization", "Bearer " + token)
        if kind == "manifests":
            req.add_header("Accept", ACCEPT)
        with opener.open(req, timeout=18) as response:
            raw = response.read(4194305)
        obj = verify(raw, digest)
        with file.open("xb") as stream:
            stream.write(raw)
        return obj

    manifest = fetch("manifests", sha)
    if "manifests" in manifest:
        sha, = [m["digest"] for m in manifest["manifests"]
                if m.get("platform", {}).get("os") == "linux" and m["platform"].get("architecture") == "amd64"]
        manifest = fetch("manifests", sha)
    config = fetch("blobs", manifest["config"]["digest"])
    platform = config["os"] + "/" + config["architecture"]
    check(all(x["mediaType"] in ("application/vnd.docker.image.rootfs.diff.tar.gzip",
                                 "application/vnd.oci.image.layer.v1.tar+gzip") for x in manifest["layers"]),
          "Unexpected compression type")
    layers = [[x["digest"], x["size"]] for x in manifest["layers"]]
    check(len(layers) == len(config["rootfs"]["diff_ids"]), "Layer count mismatch")
    return dict(image=image, platform=platform, manifest=sha, config=manifest["config"]["digest"], layers=layers)


def totals(rows):
    sizes = {}
    total = 0
    for row in rows:
        check(row["platform"] == "linux/amd64", row["image"])
        for sha, size in row["layers"]:
            check(type(size) is int and size > 0 and sizes.setdefault(sha, size) == size, "Bad layer size")
            total += size
    return dict(references=len(rows), distinctLayers=len(sizes), summedBytes=total, uniqueBytes=sum(sizes.values()))


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("dest", type=Path)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    cache, dest = args.cache, args.dest
    cache.mkdir(exist_ok=True)
    check(not dest.exists(), "New result required")

    def inspect(image):
        try:
            return collect(image, cache, offline=args.offline)
        except Exception as exc:
            return dict(image=image, error=type(exc).__name__, status=getattr(exc, "code", None))

    with ThreadPoolExecutor(max_workers=3) as pool:
        rows = list(pool.map(inspect, images()))
    failed = [x for x in rows if "error" in x]
    summary = {} if failed else totals(rows)
    print(summary, len(failed), failed[:1])
    save(dest, dict(at=datetime.now(timezone.utc).isoformat(), runtimeExecuted=False, offline=args.offline, summary=summary, rows=rows))
    sys.exit(int(bool(failed)))
