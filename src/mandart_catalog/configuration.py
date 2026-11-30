"""Read human-maintained TOML and validate occurrence-specific classifications."""

from pathlib import Path, PurePosixPath
import tomllib

CONFIG_PATH = "config/annotations.toml"


class ConfigurationError(ValueError):
    """Human-maintained configuration cannot be applied to the current sources."""


def load_configuration(root: Path, assets: list[dict]) -> tuple[dict, bytes]:
    """Validate explicit form evidence against exact current definition paths."""
    data = (root / CONFIG_PATH).read_bytes()
    config = tomllib.loads(data.decode("utf-8"))
    recognized = config.get("forms")
    if not isinstance(recognized, list) or not all(
        isinstance(form, str) and form for form in recognized
    ):
        raise ConfigurationError(
            f"{CONFIG_PATH}: forms must be an array of nonempty strings"
        )
    assignments = config.get("discovery_annotations", {})
    if not isinstance(assignments, dict):
        raise ConfigurationError(
            f"{CONFIG_PATH}: discovery_annotations must be a table"
        )
    definitions = {a["path"] for a in assets if a["kind"] == "definition"}
    for path, entry in assignments.items():
        parsed = PurePosixPath(path)
        if (
            parsed.is_absolute()
            or "\\" in path
            or ".." in parsed.parts
            or parsed.as_posix() != path
            or path not in definitions
        ):
            raise ConfigurationError(
                f"{CONFIG_PATH}: unknown or noncanonical definition path: {path}"
            )
        if not isinstance(entry, dict) or set(entry) != {"forms"}:
            raise ConfigurationError(
                f"{CONFIG_PATH}: {path}: expected a table containing forms"
            )
        forms = entry["forms"]
        if not isinstance(forms, list) or not all(isinstance(f, str) for f in forms):
            raise ConfigurationError(
                f"{CONFIG_PATH}: {path}: forms must be an array of strings"
            )
        if len(set(forms)) != len(forms) or any(f not in recognized for f in forms):
            raise ConfigurationError(
                f"{CONFIG_PATH}: {path}: unrecognized or repeated artistic form"
            )
    return config, data
