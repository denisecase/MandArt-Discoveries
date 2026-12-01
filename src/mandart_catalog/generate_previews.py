"""Generate engine previews for definitions that have no associated image."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import time
from urllib.parse import unquote

CATALOG = Path("generated/catalog/catalog.json")
# WHY: generated/ is excluded from inventory, so the catalog could not pair
#      images there. previews/ is scanned like any other source image.
PREVIEW_DIR = "previews"
PROVENANCE = "previews.json"
MAX_EDGE = 512
TIMEOUT_SECONDS = 600


def missing_definitions(root):
    """Return definition paths whose catalog thumbnail has no image."""
    catalog = json.loads((root / CATALOG).read_text(encoding="utf-8"))
    return sorted(
        unquote(d["definition_asset_id"].split(":", 1)[1])
        for d in catalog["discoveries"]
        if d["thumbnail"]["image_id"] is None
    )


def preview_name(path):
    """Return a unique file name derived from the full definition path."""
    return path.removesuffix(".mandart").replace("/", "__") + ".png"


def png_size(file):
    """Read width and height from the PNG header."""
    header = file.read_bytes()[:24]
    if header[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"Not a PNG file: {file}")
    return struct.unpack(">II", header[16:24])


def main(argv=None):
    """Return 0 when every missing preview exists afterward, otherwise 1."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    if not (root / CATALOG).is_file():
        print(
            f"{CATALOG} not found. Run: uv run mandart-catalog build", file=sys.stderr
        )
        return 1
    missing = missing_definitions(root)
    if not missing:
        print("generate-previews: no definitions are missing a preview")
        return 0
    out_dir = root / PREVIEW_DIR
    todo = [p for p in missing if not (out_dir / preview_name(p)).is_file()]
    if args.dry_run:
        for path in todo:
            print(f"would generate {PREVIEW_DIR}/{preview_name(path)} from {path}")
        print(f"generate-previews: dry run; {len(todo)} of {len(missing)} to generate")
        return 0
    failures = []
    if todo:
        cli = shutil.which("mandart-cli")
        if cli is None:
            print(
                "mandart-cli not found on PATH. Install: "
                "cargo install mandart-cli --locked",
                file=sys.stderr,
            )
            return 1
        engine = subprocess.run(
            [cli, "--version"], capture_output=True, text=True, check=False
        ).stdout.strip()
        out_dir.mkdir(exist_ok=True)
        provenance_file = out_dir / PROVENANCE
        provenance = (
            json.loads(provenance_file.read_text(encoding="utf-8"))
            if provenance_file.is_file()
            else {}
        )
        for index, path in enumerate(todo, start=1):
            name = preview_name(path)
            final = out_dir / name
            # REQ: The engine refuses to overwrite, so render to a fresh partial
            #      file and rename only after success.
            partial = out_dir / f"{name}.partial.png"
            partial.unlink(missing_ok=True)
            started = time.perf_counter()
            try:
                result = subprocess.run(
                    [cli, "preview", str(root / path), str(partial), str(MAX_EDGE)],
                    capture_output=True,
                    text=True,
                    check=False,
                    timeout=TIMEOUT_SECONDS,
                )
                ok = result.returncode == 0 and partial.is_file()
                message = (result.stderr or result.stdout).strip()
            except subprocess.TimeoutExpired:
                ok, message = False, f"timed out after {TIMEOUT_SECONDS}s"
            seconds = time.perf_counter() - started
            if ok:
                width, height = png_size(partial)
                os.replace(partial, final)
                provenance[path] = {
                    "preview": f"{PREVIEW_DIR}/{name}",
                    "engine": engine,
                    "max_edge": MAX_EDGE,
                    "width": width,
                    "height": height,
                    "sha256": hashlib.sha256(final.read_bytes()).hexdigest(),
                    "definition_sha256": hashlib.sha256(
                        (root / path).read_bytes()
                    ).hexdigest(),
                }
            else:
                partial.unlink(missing_ok=True)
                failures.append(f"{path}: {message or 'no preview written'}")
            status = "ok" if ok else "FAIL"
            print(f"[{index}/{len(todo)}] {status} {seconds:.1f}s {path}", flush=True)
        provenance_file.write_text(
            json.dumps(provenance, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
    if failures:
        print("\n".join(failures), file=sys.stderr)
        return 1
    print("generate-previews: add to config/annotations.toml [image_associations]:")
    for path in missing:
        print(f'"{path}" = "{PREVIEW_DIR}/{preview_name(path)}"')
    return 0


if __name__ == "__main__":
    sys.exit(main())
