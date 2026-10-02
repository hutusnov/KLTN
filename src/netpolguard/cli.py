"""Offline validation and comparison, not the experiment orchestrator."""

import argparse
import json

from .tam import Issue, TamInputError, load_tam, validate_tam
from .oam import load_oam, tam_digest, validate_oam
from .diff import compare, render_markdown


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="netpolguard")
    subparsers = parser.add_subparsers(dest="command", required=True)
    validate = subparsers.add_parser("validate-tam", help="Validate a TAM file offline")
    validate.add_argument("path")
    digest = subparsers.add_parser("tam-digest", help="Hash a valid TAM for OAM binding")
    digest.add_argument("path")
    for command in ("validate-oam", "diff"):
        sub = subparsers.add_parser(command)
        sub.add_argument("--tam", required=True)
        sub.add_argument("--oam", required=True)
        if command == "diff":
            sub.add_argument("--format", choices=("json", "markdown"), default="json")
    args = parser.parse_args(argv)
    try:
        if args.command in ("diff", "validate-oam"):
            tam, oam = load_tam(args.tam), load_oam(args.oam)
            if args.command == "diff":
                report = compare(tam, oam)
                print(render_markdown(report) if args.format == "markdown" else json.dumps(report, sort_keys=True, indent=2))
                return report["exitCode"]
            issues = validate_oam(oam, tam)
        else:
            tam = load_tam(args.path)
            issues = validate_tam(tam)
            if args.command == "tam-digest" and not issues:
                print(tam_digest(tam))
                return 0
    except TamInputError as exc:
        issues = [Issue("", "input.read", str(exc))]
    if args.command == "diff":
        report = {"status": "invalid", "exitCode": 2, "issues": [i.to_dict() for i in issues]}
        print(render_markdown(report) if args.format == "markdown" else json.dumps(report, sort_keys=True, indent=2))
        return 2
    report = {
        "valid": not issues,
        "validationScope": "offline-structure-and-references",
        "issues": [issue.to_dict() for issue in issues],
    }
    print(json.dumps(report, ensure_ascii=True, sort_keys=True, indent=2))
    return 2 if issues else 0
