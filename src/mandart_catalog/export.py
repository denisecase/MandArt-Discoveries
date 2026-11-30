"""Assemble deterministic derived documents. No original files are written."""

from collections import defaultdict
import json
from pathlib import Path, PurePosixPath
from typing import Any

from jsonschema import Draft202012Validator

from . import __version__
from .associations import associate
from .configuration import CONFIG_PATH, load_configuration
from .definitions import Number, parse_definition, typed_tree
from .inventory import IMAGE_EXTENSIONS, inventory, sha256
from .regions import EXCLUDED, METHOD, locate


def encode(value) -> bytes:
    """Serialize deterministic UTF-8 JSON with sorted keys and a final newline."""
    return (
        json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False)
        + "\n"
    ).encode("utf-8")


def annotation(path, config):
    """Derive human classification and contributor evidence from the current path."""
    parts = PurePosixPath(path).parts
    directories = ["/".join(parts[:i]) for i in range(1, len(parts))]
    contributor = config["contributors"].get(parts[0])

    def labels(key):
        # Original classification is attached to its own occurrence only.
        return [
            {
                "label": p,
                "basis": "original-directory",
                "source_path": "/".join(parts[: i + 1]),
            }
            for i, p in enumerate(parts[:-1])
            if p in config[key]
        ]

    assigned = parts[parts.index("MAPPED") + 1] if "MAPPED" in parts[:-2] else None
    explicit_forms = (
        config.get("discovery_annotations", {}).get(path, {}).get("forms", [])
    )
    return {
        "forms": labels("forms")
        + [
            {
                "label": form,
                "basis": "human-assigned-configuration",
                "source_path": CONFIG_PATH,
            }
            for form in sorted(explicit_forms)
        ],
        "collections": labels("collections"),
        "source_organization": directories,
        "organization_labels": labels("organization_labels"),
        "contributor": {"id": parts[0], **contributor} if contributor else None,
        "assigned_region": assigned if assigned != EXCLUDED else None,
        "assigned_source_label": assigned,
        "assigned_region_evidence": "/".join(parts[: parts.index("MAPPED") + 2])
        if assigned
        else None,
    }


def assemble(root: Path):
    """Generate all catalog documents in memory from current source contents."""
    assets = inventory(root)
    config, config_bytes = load_configuration(root, assets)
    images = [a for a in assets if a["kind"] == "image"]
    definitions = [a for a in assets if a["kind"] == "definition"]
    diagnostics = []
    discoveries: list[dict[str, Any]] = []

    def issue(code, paths, detail):
        diagnostics.append({"code": code, "paths": sorted(paths), "detail": detail})

    for asset in assets:
        asset["annotations"] = annotation(asset["path"], config)
        if (
            asset["kind"] == "image"
            and asset["media_type"]
            != IMAGE_EXTENSIONS[PurePosixPath(asset["path"]).suffix.lower()]
        ):
            issue("extension-media-mismatch", [asset["path"]], asset["media_type"])
        if asset["annotations"]["assigned_source_label"] == EXCLUDED:
            issue(
                "excluded-region-folder",
                [asset["path"]],
                "Preserved; excluded from standard region classification",
            )
    for asset in definitions:
        association = associate(
            asset, images, config.get("image_associations", {}).get(asset["path"])
        )
        try:
            data = (root / asset["path"]).read_bytes()
            if sha256(data) != asset["sha256"]:
                raise OSError(
                    f"Source changed during scanning; retry generation: {asset['path']}"
                )
            definition = parse_definition(data)
            tree = typed_tree(definition)
            parameters = {
                k: str(v) for k, v in definition.items() if isinstance(v, Number)
            }
            location = locate(definition, asset["annotations"]["assigned_source_label"])
            parse_status = "valid"
            keys = sorted(definition)
        except (ValueError, TypeError, UnicodeError) as error:
            tree, parameters, location, keys = None, {}, None, []
            parse_status = "invalid"
            issue("definition-parse-error", [asset["path"]], str(error))
        discoveries.append(
            {
                "id": asset["id"],
                "definition_asset_id": asset["id"],
                "name": PurePosixPath(asset["path"]).stem,
                "definition_sha256": asset["sha256"],
                "definition_url": asset["url"],
                "definition_tree": tree,
                "numeric_parameters": parameters,
                "format_keys": keys,
                "parse_status": parse_status,
                "annotations": asset["annotations"],
                "location": location,
                "thumbnail": association,
            }
        )
        if association["image_id"] is None:
            issue(
                "image-association-" + association["status"],
                [asset["path"]],
                association["evidence"],
            )
        if location and location["agrees"] is False:
            issue(
                "region-disagreement",
                [asset["path"]],
                f"Assigned {location['assigned_region']}; computed {location['computed_region']}",
            )
        if location and location["status"] != "mapped":
            issue(
                "location-" + location["status"],
                [asset["path"]],
                "No standard computed region",
            )
    paired = {d["thumbnail"]["image_id"] for d in discoveries}
    for asset in images:
        if asset["id"] not in paired:
            issue(
                "image-without-definition",
                [asset["path"]],
                "No same-directory exact-stem definition; may be an illustration or resource",
            )
    hashes, names = defaultdict(list), defaultdict(list)
    for asset in assets:
        hashes[(asset["kind"], asset["sha256"])].append(asset)
        names[(asset["kind"], asset["filename"])].append(asset)
    duplicates = [
        {"kind": kind, "sha256": digest, "occurrence_ids": [a["id"] for a in group]}
        for (kind, digest), group in sorted(hashes.items())
        if len(group) > 1
    ]
    for (_, name), group in sorted(names.items()):
        if len(group) > 1:
            issue(
                "filename-content-collision"
                if len({a["sha256"] for a in group}) > 1
                else "repeated-filename",
                [a["path"] for a in group],
                name,
            )
    for path in sorted(config.get("image_associations", {})):
        if path not in {a["path"] for a in definitions}:
            issue(
                "association-definition-missing",
                [path],
                "Configured definition is absent",
            )
    counts = catalog_counts(assets, discoveries)
    source_digest = sha256(
        encode([{k: a[k] for k in ("path", "sha256")} for a in assets])
    )
    catalog = {
        "schema_version": "2.0.0",
        "generator_version": __version__,
        "source": {
            "repository": "denisecase/MandArt-Discoveries",
            "url_resolution": "relative-to-catalog",
            "asset_manifest_sha256": source_digest,
            "map": {
                "path": "MandArtMap.png",
                "sha256": sha256((root / "MandArtMap.png").read_bytes()),
                "method": METHOD,
            },
            "annotations_sha256": sha256(config_bytes),
            "notice_paths": ["LICENSE", "README.md", "brucehjohnson/index.md"],
        },
        "counts": counts,
        "assets": assets,
        "discoveries": discoveries,
        "duplicate_content_groups": duplicates,
    }
    diagnostics.sort(key=lambda d: (d["code"], d["paths"], d["detail"]))
    report = {"schema_version": "2.0.0", "counts": counts, "diagnostics": diagnostics}
    return {
        "catalog.json": encode(catalog),
        "diagnostics.json": encode(report),
        "legacy-catalog.json": encode(gallery(discoveries)),
    }


def validate(catalog, project):
    """Validate the enhanced catalog against the versioned JSON Schema."""
    schema = json.loads((project / "schemas/catalog.schema.json").read_bytes())
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema).validate(catalog)


def gallery(discoveries):
    """Lightweight current Gallery projection; occurrence ordering is retained."""
    return [
        {
            "name": d["name"],
            "mandart_url": d["definition_url"],
            "png_path": d["thumbnail"]["url"],
        }
        for d in discoveries
        if d["parse_status"] == "valid"
    ]


def catalog_counts(assets, discoveries):
    """Derive inventory statistics from the current catalog records."""
    definitions = [a for a in assets if a["kind"] == "definition"]
    images = [a for a in assets if a["kind"] == "image"]
    paired = {d["thumbnail"]["image_id"] for d in discoveries}
    mapped = [
        d for d in discoveries if d["location"] and d["location"]["assigned_region"]
    ]
    return {
        "definitions": len(definitions),
        "images": len(images),
        "pairs": sum(d["thumbnail"]["image_id"] is not None for d in discoveries),
        "missing_images": sum(d["thumbnail"]["image_id"] is None for d in discoveries),
        "images_without_definition": sum(a["id"] not in paired for a in images),
        "unique_definition_contents": len({a["sha256"] for a in definitions}),
        "unique_image_contents": len({a["sha256"] for a in images}),
        "mapped_definitions": len(mapped),
        "mapped_regions": len({d["location"]["assigned_region"] for d in mapped}),
        "jpeg_named_png": sum(
            a["media_type"] == "image/jpeg"
            and PurePosixPath(a["path"]).suffix.lower() == ".png"
            for a in images
        ),
        "legacy_entries": len(gallery(discoveries)),
    }


def check(root, documents):
    """Validate current structure and relationships, never historical expectations."""
    from jsonschema import ValidationError

    from .inventory import artwork_url, occurrence_id

    catalog = json.loads(documents["catalog.json"])
    errors = []
    try:
        validate(catalog, root)
    except ValidationError as error:
        return [f"Catalog schema: {error.message}"]
    assets = {a["id"]: a for a in catalog["assets"]}
    discoveries = catalog["discoveries"]
    manifest = [{k: a[k] for k in ("path", "sha256")} for a in catalog["assets"]]
    if catalog["source"]["asset_manifest_sha256"] != sha256(encode(manifest)):
        errors.append("Asset manifest digest is inconsistent")
    map_asset = next(
        (a for a in assets.values() if a["path"] == "MandArtMap.png"), None
    )
    if map_asset is None or map_asset["sha256"] != catalog["source"]["map"]["sha256"]:
        errors.append("Map reference does not match the current map asset")
    if len(assets) != len(catalog["assets"]):
        errors.append("Duplicate asset occurrence IDs")
    if len({a["path"] for a in assets.values()}) != len(assets):
        errors.append("Duplicate asset paths")
    if len({d["id"] for d in discoveries}) != len(discoveries):
        errors.append("Duplicate discovery IDs")
    if {d["id"] for d in discoveries} != {
        a["id"] for a in assets.values() if a["kind"] == "definition"
    }:
        errors.append("Discovery records must cover all definition occurrences")
    for a in assets.values():
        if a["id"] != occurrence_id(a["path"]) or a["url"] != artwork_url(a["path"]):
            errors.append(f"Asset identity/URL mismatch: {a['path']}")
    for d in discoveries:
        a = assets.get(d["definition_asset_id"])
        if a is None or a["kind"] != "definition":
            errors.append(f"Invalid definition reference: {d['id']}")
            continue
        if (d["id"], d["definition_sha256"], d["definition_url"], d["annotations"]) != (
            a["id"],
            a["sha256"],
            a["url"],
            a["annotations"],
        ):
            errors.append(f"Inconsistent discovery metadata: {d['id']}")
        thumbnail = d["thumbnail"]
        candidates = thumbnail["candidate_ids"]
        if any(i not in assets or assets[i]["kind"] != "image" for i in candidates):
            errors.append(f"Invalid image candidate: {d['id']}")
        selected = assets.get(thumbnail["image_id"])
        if thumbnail["image_id"] is not None:
            if (
                selected is None
                or selected["kind"] != "image"
                or selected["url"] != thumbnail["url"]
                or selected["id"] not in candidates
            ):
                errors.append(f"Invalid selected image: {d['id']}")
        elif thumbnail["url"] is not None:
            errors.append(f"Image URL without associated image: {d['id']}")
        if d["parse_status"] == "valid":
            if not d["definition_tree"] or d["definition_tree"]["type"] != "object":
                errors.append(f"Missing parsed definition: {d['id']}")
                continue
            numeric_fields = {
                k: v["value"]
                for k, v in d["definition_tree"]["value"].items()
                if v["type"] == "number"
            }
            if numeric_fields != d["numeric_parameters"]:
                errors.append(f"Numeric parameter mismatch: {d['id']}")
            # A wrong source type is intentionally retained as a diagnostic.
            source_fields = {
                k: Number(v["value"]) if v["type"] == "number" else None
                for k, v in d["definition_tree"]["value"].items()
            }
            if d["location"] != locate(
                source_fields, d["annotations"]["assigned_source_label"]
            ):
                errors.append(f"Inconsistent computed location: {d['id']}")
        elif d["definition_tree"] is not None or d["location"] is not None:
            errors.append(f"Invalid definition has parsed metadata: {d['id']}")
    hashes = defaultdict(list)
    for a in catalog["assets"]:
        hashes[(a["kind"], a["sha256"])].append(a["id"])
    expected_groups = [
        {"kind": kind, "sha256": digest, "occurrence_ids": ids}
        for (kind, digest), ids in sorted(hashes.items())
        if len(ids) > 1
    ]
    if catalog["duplicate_content_groups"] != expected_groups:
        errors.append("Duplicate-content relationships are inconsistent")
    if catalog["counts"] != catalog_counts(catalog["assets"], discoveries):
        errors.append("Counts do not describe current catalog records")
    if json.loads(documents["legacy-catalog.json"]) != gallery(discoveries):
        errors.append("Gallery export does not match current discoveries")
    report = json.loads(documents["diagnostics.json"])
    if (
        report.get("schema_version") != catalog["schema_version"]
        or report.get("counts") != catalog["counts"]
    ):
        errors.append("Diagnostic report metadata does not match catalog")
    diagnostics = report.get("diagnostics")
    if not isinstance(diagnostics, list) or any(
        not isinstance(d, dict)
        or set(d) != {"code", "paths", "detail"}
        or not isinstance(d["code"], str)
        or not isinstance(d["detail"], str)
        or not isinstance(d["paths"], list)
        or any(not isinstance(p, str) for p in d["paths"])
        for d in diagnostics
    ):
        errors.append("Invalid diagnostic report structure")
    return errors
