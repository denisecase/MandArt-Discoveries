"""Explicit path evidence; never guess thumbnails from hashes or rename stems."""

from pathlib import PurePosixPath

from .configuration import CONFIG_PATH


def associate(
    definition: dict, images: list[dict], explicit: str | None = None
) -> dict:
    """Associate an image using explicit metadata or unambiguous local stem evidence."""
    if explicit is not None:
        selected = next((a for a in images if a["path"] == explicit), None)
        return {
            "status": "explicit" if selected else "invalid-explicit",
            "image_id": selected["id"] if selected else None,
            "url": selected["url"] if selected else None,
            "candidate_ids": [selected["id"]] if selected else [],
            "evidence": f"{CONFIG_PATH} image_associations: {explicit}",
        }
    path = PurePosixPath(definition["path"])
    candidates = [a for a in images if PurePosixPath(a["path"]).stem == path.stem]
    local = [a for a in candidates if PurePosixPath(a["path"]).parent == path.parent]
    selected = local[0] if len(local) == 1 else None
    status = (
        "same-directory-stem" if selected else "ambiguous" if candidates else "missing"
    )
    return {
        "status": status,
        "image_id": selected["id"] if selected else None,
        "url": selected["url"] if selected else None,
        "candidate_ids": [a["id"] for a in candidates],
        "evidence": "exact case-sensitive stem in the same directory; not visual verification"
        if selected
        else "same stem elsewhere is insufficient evidence"
        if candidates
        else "no exact-stem image",
    }
