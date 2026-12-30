"""Build a Windows x64 offline ZIP from the project wheel and locked dependency wheels."""

import argparse
import hashlib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

LAUNCHER = r"""@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONHOME="
set "PYTHONPATH="
if not exist ".venv\Scripts\netpolguard.exe" (
    python -I -c "import sys,sysconfig;sys.exit(0 if sys.version_info[:2]==(3,12) and sysconfig.get_platform()=='win-amd64' else 2)" || goto :error
    python -I -m venv .venv || goto :error
    .venv\Scripts\python.exe -I -m pip --isolated install --disable-pip-version-check --no-index --find-links wheels --require-hashes -r requirements.lock || goto :error
)
.venv\Scripts\python.exe -I -m pip check || goto :error
.venv\Scripts\netpolguard.exe ui --port 8741 %*
if errorlevel 1 goto :error
exit /b 0
:error
echo Check Python 3.12 x64, port 8741 and the extracted folder.
pause
exit /b 1
"""


def build(project, dependencies, target):
    locked = (ROOT / "requirements.lock").read_text().strip().splitlines()
    wheels = []
    for line in locked:
        name, version = line.split("==")
        prefix = f"{name.replace('-', '_')}-{version}-".lower()
        (wheel,) = [
            p for p in dependencies.glob("*.whl") if p.name.lower().startswith(prefix)
        ]
        wheels.append(wheel)
    locked.append("netpolguard==" + project.name.split("-")[1])
    wheels.append(project)
    with zipfile.ZipFile(target, "x", zipfile.ZIP_DEFLATED) as z:
        for index, wheel in enumerate(wheels):
            locked[index] += (
                " --hash=sha256:" + hashlib.sha256(wheel.read_bytes()).hexdigest()
            )
            z.write(wheel, "wheels/" + wheel.name)
        z.writestr("requirements.lock", "\n".join(locked) + "\n")
        z.writestr("Mo-Web-UI.cmd", LAUNCHER.replace("\n", "\r\n"))
        for pattern in (
            "examples/*/*.yaml",
            "examples/*/*.json",
            "docs/web-ui.md",
            "docs/workspace-cli.md",
            "docs/install-cli.md",
            "LICENSE",
        ):
            for p in ROOT.glob(pattern):
                z.write(p, p.relative_to(ROOT).as_posix())
        z.writestr(
            "HUONG-DAN.txt",
            (
                "NetPolGuard Workbench\r\nWindows x64, CPython 3.12, venv, pip.\r\n"
                "Giải nén vào thư mục mới. Chạy Mo-Web-UI.cmd rồi chọn Shop Demo.\r\n"
                "Nếu trình duyệt không tự mở, truy cập http://127.0.0.1:8741.\r\n"
                "Mở docs/web-ui.md để xem hướng dẫn chi tiết. Dừng bằng Ctrl+C sau khi chạy xong.\r\n"
                "Có dữ liệu mẫu đã đổi thông tin nhận dạng. Không kèm thông tin đăng nhập hoặc mô hình.\r\n"
            ).encode("utf-8-sig"),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for arg in ("project", "dependencies", "target"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    build(args.project, args.dependencies, args.target)
