"""Read a single bounded, private menu without following links."""

from __future__ import annotations

import json
import os
import re
import stat
from contextlib import ExitStack
from pathlib import Path

from .const import MAX_BYTES


def valid_filename(filename: str) -> bool:
    """Allow simple JSON basenames, never paths, hidden files or URLs."""
    return bool(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,119}\.json", filename))


def _reject_constant(_value: str) -> None:
    raise ValueError("Invalid JSON number")


def read_menu(config_dir: str, filename: str) -> bytes:
    """Run in the executor. Pin each directory separately on HA Linux hosts."""
    if not valid_filename(filename):
        raise ValueError("Invalid filename")
    root = Path(config_dir).resolve(strict=True)
    with ExitStack() as stack:
        if os.open in os.supports_dir_fd and hasattr(os, "O_NOFOLLOW"):
            directory = None
            flags = os.O_RDONLY | os.O_NOFOLLOW
            for part in (root, "data", "garmin"):
                directory = os.open(part, flags | os.O_DIRECTORY, dir_fd=directory)
                stack.callback(os.close, directory)
            fd = os.open(filename, flags | os.O_NONBLOCK, dir_fd=directory)
            file = stack.enter_context(os.fdopen(fd, "rb"))
        else:
            path = root / "data" / "garmin" / filename
            if path.resolve(strict=True) != path or not path.is_file():
                raise ValueError("Invalid menu path")
            file = stack.enter_context(path.open("rb"))

        info = os.fstat(file.fileno())
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_nlink != 1
            or info.st_size > MAX_BYTES
        ):
            raise ValueError("Invalid menu file")
        data = file.read(MAX_BYTES + 1)

    if len(data) > MAX_BYTES:
        raise ValueError("Menu too large")
    menu = json.loads(data.decode("utf-8"), parse_constant=_reject_constant)
    if not isinstance(menu, dict) or not isinstance(menu.get("items"), list):
        raise ValueError("Invalid menu")
    return data
