"""Check the Linux CLI image against offline TAM/OAM fixtures with no network."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def check_image(image):
    with tempfile.TemporaryDirectory() as directory:
        folder = Path(directory)
        folder.chmod(0o755)
        (folder / "tam.yaml").write_bytes(Path("examples/tam/minimal.yaml").read_bytes())
        args = ["docker", "run", "--rm", "--network=none", "--read-only", "--cap-drop=ALL",
                "--security-opt=no-new-privileges", "--tmpfs", "/tmp:rw,noexec,nosuid,size=16m",
                "-v", f"{folder.resolve()}:/work:ro"]
        user = subprocess.check_output(["docker", "image", "inspect", "--format", "{{.Config.User}}", image],
                                       text=True).strip()
        if user != "65532:65532":
            raise ValueError("Unexpected container user")
        subprocess.run(args + ["--entrypoint", "kubectl", image, "version", "--client"], check=True)
        subprocess.run(args + ["--entrypoint", "python", image, "-m", "netpolguard.remediation", "--help"],
                       check=True, stdout=subprocess.DEVNULL)
        subprocess.run(args + [image, "validate-tam", "tam.yaml"], check=True)
        for case, outcome, code in (("match", None, 0), ("over-permission", "connected", 1),
                                    ("under-permission", "timeout", 1)):
            oam = json.loads(Path("examples/oam/match.json").read_text(encoding="utf8"))
            if outcome:
                for attempt in oam["attempts"]:
                    attempt["outcome"] = outcome
            (folder / "oam.json").write_text(json.dumps(oam), encoding="utf8")
            result = subprocess.run(args + [image, "diff", "--tam", "tam.yaml", "--oam", "oam.json"],
                                    text=True, stdout=subprocess.PIPE)
            data = json.loads(result.stdout)
            if (code != result.returncode or code != data["exitCode"]
                    or data["summary"][case] != (1 if code else 2) or data["summary"]["coverage"] != 1):
                raise ValueError((case, result.returncode, data))
            print(json.dumps(dict(case=case, exitCode=code, summary=data["summary"])))


if __name__ == "__main__":
    check_image(sys.argv[1])
