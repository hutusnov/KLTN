"""Opt-in progress channel for one local CLI process. Never alters a verdict."""

import json
import os
from pathlib import Path

from .core import ValidationError

_folder = os.environ.get("NETPOLGUARD_UI_PROGRESS")


def checkpoint(stage=None, done=None, total=None):
    if not _folder:
        return
    folder = Path(_folder)
    if stage not in {"cleanup", "finished"} and (folder / "cancel").is_file():
        raise ValidationError(
            "Đã yêu cầu dừng đo. Không dùng dữ liệu dở dang làm kết luận."
        )
    if not stage:
        return
    try:
        tmp = folder / "progress.tmp"
        tmp.write_text(
            json.dumps(dict(stage=stage, done=done, total=total)), encoding="utf8"
        )
        tmp.replace(folder / "progress.json")
    except OSError:
        # A display error must never interrupt probe cleanup.
        pass
