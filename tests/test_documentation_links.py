"""Catch broken local artwork links before publishing; Lychee checks all links in CI."""

import os
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

from mandart_catalog.inventory import EXCLUDED_ROOTS, IMAGE_EXTENSIONS

ROOT = Path(__file__).resolve().parents[1]
DESTINATIONS = re.compile(
    r"\b(?:href|src)=[\"']([^\"']+)[\"']"
    r"|\]\(<?([^)>\r\n]+)>?\)"
    r"|^\s*\[[^\]]+\]:\s*<?([^\s>]+)>?",
    re.MULTILINE,
)


def test_documentation_local_asset_links_resolve():
    failures = []
    for folder, directories, files in os.walk(ROOT):
        here = Path(folder)
        directories[:] = [
            name
            for name in directories
            if not (here / name).is_symlink()
            and not (here == ROOT and name in EXCLUDED_ROOTS - {"docs"})
        ]
        for name in files:
            document = here / name
            if document.suffix.lower() not in {".md", ".html"}:
                continue
            for match in DESTINATIONS.finditer(document.read_text(encoding="utf-8")):
                value = next(group for group in match.groups() if group is not None)
                url = urlsplit(value)
                if url.scheme or url.netloc:
                    continue
                path = unquote(url.path)
                if Path(path).suffix.lower() not in {".mandart", *IMAGE_EXTENSIONS}:
                    continue
                target = (
                    ROOT / path.lstrip("/")
                    if path.startswith("/")
                    else document.parent / path
                ).resolve()
                valid = target.is_relative_to(ROOT) and target.is_file()
                # Windows permits case mismatches that fail on the Linux CI runner.
                if valid:
                    parent = ROOT
                    for part in target.relative_to(ROOT).parts:
                        if part not in {child.name for child in parent.iterdir()}:
                            valid = False
                            break
                        parent /= part
                if not valid:
                    failures.append(f"{document.relative_to(ROOT)}: {value}")
    assert not failures, "Unresolved local artwork links:\n" + "\n".join(failures)
