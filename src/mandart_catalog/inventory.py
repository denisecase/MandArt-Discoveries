"""Inventory source occurrences without following symlinks or touching source bytes."""

import hashlib
import os
from pathlib import Path
from urllib.parse import quote

REPOSITORY = "MandArt-Discoveries"
IMAGE_EXTENSIONS = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}
EXCLUDED_ROOTS = {
    ".git",
    ".github",
    ".vscode",
    "src",
    "tests",
    "config",
    "schemas",
    "docs",
    "generated",
    ".venv",
    "node_modules",
    ".pytest_cache",
    ".ruff_cache",
    "build",
    "dist",
    "site",
    ".cache",
}


def sha256(data: bytes) -> str:
    """Return the SHA-256 digest of the supplied bytes."""
    return hashlib.sha256(data).hexdigest()


def occurrence_id(path: str) -> str:
    """Return a stable identity for an exact repository-relative path."""
    return f"{REPOSITORY}:{quote(path, safe='/')}"


def artwork_url(path: str) -> str:
    """Encode a source URL relative to the generated catalog document."""
    # Input is always a literal repository path, never an already encoded URL.
    # Resolve against generated/catalog/catalog.json, not the application's page URL.
    return "../../" + quote(path, safe="/")


def media_type(data: bytes) -> str:
    """Detect supported image formats from their file signatures."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    return "application/octet-stream"


def inventory(root: Path) -> list[dict]:
    """Read discovery occurrences while excluding development and output directories."""
    assets = []
    for folder, dirs, files in os.walk(root, followlinks=False):
        here = Path(folder)
        dirs[:] = sorted(
            d
            for d in dirs
            if not (here / d).is_symlink()
            and not (here == root and d in EXCLUDED_ROOTS)
        )
        for name in sorted(files):
            file = here / name
            if file.suffix.lower() not in {".mandart", *IMAGE_EXTENSIONS}:
                continue
            if file.is_symlink():
                raise ValueError(f"Source asset is a symlink: {file}")
            path = file.relative_to(root).as_posix()
            data = file.read_bytes()
            assets.append(
                {
                    "id": occurrence_id(path),
                    "path": path,
                    "filename": name,
                    "kind": "definition"
                    if file.suffix.lower() == ".mandart"
                    else "image",
                    "sha256": sha256(data),
                    "byte_size": len(data),
                    "url": artwork_url(path),
                    "media_type": "application/json"
                    if file.suffix.lower() == ".mandart"
                    else media_type(data),
                }
            )
    return sorted(assets, key=lambda a: a["path"])
