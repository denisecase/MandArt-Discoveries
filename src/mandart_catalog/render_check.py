"""Render every definition with mandart-cli into a temporary directory."""

import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

from .inventory import inventory

# WHY: Small previews keep the check fast; engine acceptance is what is verified.
MAX_EDGE = "64"
TIMEOUT_SECONDS = 300


def main(argv=None):
    """Return 0 when the engine renders every definition, otherwise 1."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args(argv)
    root = args.root.resolve()
    cli = shutil.which("mandart-cli")
    if cli is None:
        print(
            "mandart-cli not found on PATH. Install: "
            "cargo install mandart-cli --locked",
            file=sys.stderr,
        )
        return 1
    try:
        definitions = [a["path"] for a in inventory(root) if a["kind"] == "definition"]
    except (OSError, ValueError) as error:
        print(str(error), file=sys.stderr)
        return 1
    failures = []
    with tempfile.TemporaryDirectory() as temp:
        for index, path in enumerate(definitions, start=1):
            # REQ: Output names are unique because the engine refuses to overwrite.
            output = Path(temp) / f"{index}.png"
            started = time.perf_counter()
            try:
                result = subprocess.run(
                    [cli, "preview", str(root / path), str(output), MAX_EDGE],
                    capture_output=True,
                    text=True,
                    check=False,
                    timeout=TIMEOUT_SECONDS,
                )
            except subprocess.TimeoutExpired:
                failures.append(f"{path}: timed out after {TIMEOUT_SECONDS}s")
                print(f"[{index}/{len(definitions)}] TIMEOUT {path}", flush=True)
                continue
            seconds = time.perf_counter() - started
            if result.returncode != 0 or not output.is_file():
                message = (result.stderr or result.stdout).strip()
                failures.append(f"{path}: {message or 'no preview written'}")
                status = "FAIL"
            else:
                status = "ok"
            print(
                f"[{index}/{len(definitions)}] {status} {seconds:.1f}s {path}",
                flush=True,
            )
    if failures:
        print("\n".join(failures), file=sys.stderr)
        print(
            f"render-check: {len(failures)} of {len(definitions)} failed",
            file=sys.stderr,
        )
        return 1
    print(f"render-check: passed; {len(definitions)} definitions rendered")
    return 0


if __name__ == "__main__":
    sys.exit(main())
