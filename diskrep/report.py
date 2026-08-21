"""Aggregate disk usage for the direct children of a directory.

The scanner is deliberately small: it walks each top-level entry once,
counts regular files, and skips symbolic links so that a link farm or a
loop cannot inflate the totals. Hard links are counted once per
``(device, inode)`` pair, which matches what ``du`` reports.
"""

from __future__ import annotations

import json
import stat
from dataclasses import dataclass
from pathlib import Path

MB = 1024 * 1024


@dataclass(frozen=True)
class Entry:
    """One aggregated top-level directory."""

    path: str
    size_bytes: int
    files: int

    @property
    def size_mb(self) -> float:
        return self.size_bytes / MB

    def as_dict(self) -> dict[str, object]:
        """Return a JSON-friendly view of this entry."""
        return {
            "path": self.path,
            "size_bytes": self.size_bytes,
            "size_mb": round(self.size_mb, 1),
            "files": self.files,
        }


def measure(path: Path, seen: set[tuple[int, int]] | None = None) -> tuple[int, int]:
    """Return ``(bytes, files)`` for *path*.

    Symbolic links contribute nothing and are never followed. Unreadable
    directories are treated as empty instead of aborting the scan.
    """
    if seen is None:
        seen = set()
    try:
        info = path.lstat()
    except OSError:
        return 0, 0
    if stat.S_ISLNK(info.st_mode):
        return 0, 0
    if stat.S_ISREG(info.st_mode):
        key = (info.st_dev, info.st_ino)
        if key in seen:
            return 0, 0
        seen.add(key)
        return info.st_size, 1
    if not stat.S_ISDIR(info.st_mode):
        return 0, 0
    total = 0
    count = 0
    try:
        children = sorted(path.iterdir())
    except OSError:
        return 0, 0
    for child in children:
        child_bytes, child_files = measure(child, seen)
        total += child_bytes
        count += child_files
    return total, count


def collect(root: Path, min_mb: float = 0.0, top: int = 15) -> list[Entry]:
    """Collect entries under *root* at or above *min_mb*, largest first."""
    if top <= 0:
        raise ValueError("top must be positive")
    rows: list[Entry] = []
    for child in sorted(root.iterdir()):
        size_bytes, files = measure(child)
        if size_bytes < min_mb * MB:
            continue
        rows.append(Entry(path=str(child), size_bytes=size_bytes, files=files))
    rows.sort(key=lambda row: (-row.size_bytes, row.path))
    return rows[:top]


def render_table(rows: list[Entry], min_mb: float) -> str:
    """Render *rows* as a fixed-width table with a totals footer."""
    header = f"{'SIZE(MB)':>10}  {'FILES':>7}  PATH"
    lines = [header, "-" * len(header)]
    for row in rows:
        lines.append(f"{row.size_mb:>10.1f}  {row.files:>7}  {row.path}")
    if not rows:
        lines.append(f"no entry at or above {min_mb:g} MB")
        return "\n".join(lines)
    total = sum(row.size_mb for row in rows)
    lines.append("-" * len(header))
    lines.append(f"{total:>10.1f}  {'':>7}  {len(rows)} entries")
    return "\n".join(lines)


def render_json(rows: list[Entry], root: Path) -> str:
    """Render *rows* as a JSON document keyed by the scanned root."""
    payload = {
        "root": str(root),
        "entries": [row.as_dict() for row in rows],
        "total_bytes": sum(row.size_bytes for row in rows),
    }
    return json.dumps(payload, indent=2, sort_keys=True)
