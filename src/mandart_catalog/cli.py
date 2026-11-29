"""Build derived artifacts, or check them without writing any files."""

import argparse
from pathlib import Path
import sys

from .export import assemble, check


def main():
    """Build or validate artifacts for the selected current repository tree."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["build", "check"])
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    root = args.root.resolve()
    try:
        documents = assemble(root)
        errors = check(root, documents)
        output = root / "generated/catalog"
        # Neither generated-directory links nor existing file links may redirect writes.
        if any(p.is_symlink() for p in (root / "generated", output)):
            errors.append("Generated output directory must not be a symlink")
        for name, data in documents.items():
            target = output / name
            if target.is_symlink():
                errors.append(f"Generated file must not be a symlink: {name}")
            if args.command == "check" and (
                not target.is_file() or target.read_bytes() != data
            ):
                errors.append(f"Missing or stale generated artifact: {name}")
        if errors:
            print("\n".join(errors), file=sys.stderr)
            return 1
        if args.command == "build":
            output.mkdir(parents=True, exist_ok=True)
            for name, data in documents.items():
                (output / name).write_bytes(data)
        print(
            f"{args.command}: passed; 3 deterministic artifacts; current inventory and internal consistency verified"
        )
        return 0
    except (OSError, ValueError) as error:
        print(str(error), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
