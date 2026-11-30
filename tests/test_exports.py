"""End-to-end regressions use small, editable source trees, not production counts."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.parse import unquote, urljoin

import pytest

from mandart_catalog.export import assemble, check, encode, gallery
from mandart_catalog.inventory import artwork_url, inventory, occurrence_id, sha256

ROOT = Path(__file__).resolve().parents[1]
PNG = b"\x89PNG\r\n\x1a\nfixture"
DEFINITION = (
    b'{"xCenter":-1.40119972190211,"yCenter":2.90268339044e-05,"scale":3600000000}'
)


def write(root, path, data):
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    return target


@pytest.fixture
def source(tmp_path):
    shutil.copytree(ROOT / "config", tmp_path / "config")
    config_path = tmp_path / "config/annotations.toml"
    config_path.write_text(
        config_path.read_text().split("[image_associations]")[0], encoding="utf-8"
    )
    shutil.copytree(ROOT / "schemas", tmp_path / "schemas")
    write(tmp_path, "MandArtMap.png", PNG)
    write(tmp_path, "README.md", b"Maintainer documentation\n")
    write(tmp_path, "brucehjohnson/MAPPED/Db01/Frame.mandart", DEFINITION)
    write(tmp_path, "brucehjohnson/MAPPED/Db01/Frame.png", PNG)
    write(tmp_path, "brucehjohnson/Diamonds/Diamond.mandart", DEFINITION)
    write(tmp_path, "brucehjohnson/Diamonds/Diamond.png", b"\xff\xd8\xffjpeg")
    write(tmp_path, "working/Frame.mandart", DEFINITION)
    return tmp_path


def run_cli(source, command):
    return subprocess.run(
        [sys.executable, "-m", "mandart_catalog.cli", command, "--root", str(source)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


def records(documents):
    return json.loads(documents["catalog.json"])


def test_current_repository_structure_and_consistency():
    documents = assemble(ROOT)
    assert check(ROOT, documents) == []
    catalog = records(documents)
    assert len(catalog["assets"]) == len(inventory(ROOT))
    assert catalog["counts"]["legacy_entries"] == len(gallery(catalog["discoveries"]))


def test_edit_add_rename_classify_and_remove_normally(source):
    original = records(assemble(source))
    write(source, "README.md", b"Entirely rewritten, ordinary documentation.\n")
    assert records(assemble(source)) == original
    path = "brucehjohnson/AAA/New.mandart"
    write(source, path, b'{"xCenter":0,"yCenter":0,"scale":1.2300e+002}')
    first = assemble(source)
    assert check(source, first) == []
    assert (
        records(first)["counts"]["definitions"] == original["counts"]["definitions"] + 1
    )
    entry = next(
        d for d in records(first)["discoveries"] if d["id"] == occurrence_id(path)
    )
    assert entry["numeric_parameters"]["scale"] == "1.2300e+002"
    assert entry["annotations"]["collections"][0]["label"] == "AAA"
    assert entry["annotations"]["contributor"]["name"] == "Bruce H. Johnson"
    renamed = "brucehjohnson/AAA/Corrected name.mandart"
    (source / path).rename(source / renamed)
    changed = assemble(source)
    assert check(source, changed) == []
    assert occurrence_id(path) not in {d["id"] for d in records(changed)["discoveries"]}
    (source / renamed).write_bytes(b'{"xCenter":0.1,"yCenter":0.0625,"scale":10}')
    fixed = assemble(source)
    assert check(source, fixed) == []
    config_path = source / "config/annotations.toml"
    config_path.write_text(
        config_path.read_text().replace("forms = [", 'forms = ["AAA", ', 1),
        encoding="utf-8",
    )
    classified = records(assemble(source))
    entry = next(
        d for d in classified["discoveries"] if d["id"] == occurrence_id(renamed)
    )
    assert entry["annotations"]["forms"][0]["label"] == "AAA"
    (source / renamed).unlink()
    assert records(assemble(source))["counts"] == original["counts"]


def test_gallery_is_current_and_uses_explicit_images(source):
    config_path = source / "config/annotations.toml"
    with config_path.open("a", encoding="utf-8") as file:
        file.write(
            '\n[image_associations]\n"working/Frame.mandart" = "brucehjohnson/Diamonds/Diamond.png"\n'
        )
    documents = assemble(source)
    assert check(source, documents) == []
    catalog = records(documents)
    entry = next(
        d
        for d in catalog["discoveries"]
        if d["id"] == occurrence_id("working/Frame.mandart")
    )
    assert entry["thumbnail"]["status"] == "explicit"
    assert entry["annotations"]["contributor"] is None
    assert entry["annotations"]["forms"] == []
    assert json.loads(documents["legacy-catalog.json"]) == gallery(
        catalog["discoveries"]
    )
    assert len(gallery(catalog["discoveries"])) == len(catalog["discoveries"])


def test_diagnostics_change_when_source_information_is_fixed(source):
    definition = "brucehjohnson/MAPPED/Db01/Frame.mandart"
    write(source, definition, b'{"xCenter":0,"yCenter":0}')
    write(source, "working/Broken.mandart", b"invalid JSON")
    config_path = source / "config/annotations.toml"
    with config_path.open("a", encoding="utf-8") as file:
        file.write(
            '\n[image_associations]\n"working/Frame.mandart" = "missing.png"\n"missing.mandart" = "missing.png"\n'
        )
    broken = assemble(source)
    assert (
        check(source, broken) == []
    )  # Source discrepancies are data, not historical locks.
    codes = {d["code"] for d in json.loads(broken["diagnostics.json"])["diagnostics"]}
    assert {
        "region-disagreement",
        "definition-parse-error",
        "image-association-invalid-explicit",
        "association-definition-missing",
    } <= codes
    assert len(gallery(records(broken)["discoveries"])) < len(
        records(broken)["discoveries"]
    )
    write(source, definition, DEFINITION)
    write(source, "working/Broken.mandart", DEFINITION)
    corrected = assemble(source)
    assert check(source, corrected) == []
    codes = {
        d["code"] for d in json.loads(corrected["diagnostics.json"])["diagnostics"]
    }
    assert "region-disagreement" not in codes
    assert "definition-parse-error" not in codes


def test_source_only_has_current_hashes_and_relative_urls(source):
    special = "brucehjohnson/é #%20.mandart"
    write(source, special, b'{\r\n"xCenter":0,"yCenter":0\r\n}')
    catalog = records(assemble(source))
    assert "baseline_commit" not in catalog["source"]
    for asset in catalog["assets"]:
        assert asset["sha256"] == sha256((source / asset["path"]).read_bytes())
        assert "repository_sha256" not in asset
        local = urljoin(
            (source / "generated/catalog/catalog.json").as_uri(), asset["url"]
        )
        assert unquote(local).endswith(asset["path"])
        published = urljoin(
            "https://raw.githubusercontent.com/owner/repo/COMMIT/generated/catalog/catalog.json",
            asset["url"],
        )
        assert (
            published
            == "https://raw.githubusercontent.com/owner/repo/COMMIT/"
            + asset["url"].removeprefix("../../")
        )
    before = next(a["sha256"] for a in catalog["assets"] if a["path"] == special)
    (source / special).write_bytes(
        (source / special).read_bytes().replace(b"\r\n", b"\n")
    )
    after = next(
        a["sha256"] for a in records(assemble(source))["assets"] if a["path"] == special
    )
    assert before != after  # Never hide delivery-byte differences by normalizing.


def test_all_development_directories_are_excluded(source):
    original = inventory(source)
    for folder in (
        "src",
        "tests/fixtures",
        "config",
        "schemas",
        "docs",
        ".venv",
        "generated",
        "build",
        "dist",
        "site",
        ".cache",
    ):
        write(source, folder + "/not-art.mandart", DEFINITION)
        write(source, folder + "/not-art.png", PNG)
    assert inventory(source) == original


def test_build_and_check_do_not_write_sources(source):
    before = {
        p.relative_to(source): p.read_bytes() for p in source.rglob("*") if p.is_file()
    }
    result = run_cli(source, "build")
    assert result.returncode == 0, result.stderr
    assert all((source / p).read_bytes() == data for p, data in before.items())
    artifacts = sorted((source / "generated/catalog").glob("*.json"))
    states = [(p.stat().st_mtime_ns, p.read_bytes()) for p in artifacts]
    result = run_cli(source, "check")
    assert result.returncode == 0, result.stderr
    assert states == [(p.stat().st_mtime_ns, p.read_bytes()) for p in artifacts]
    write(source, "working/Fresh.mandart", DEFINITION)
    result = run_cli(source, "check")
    assert result.returncode == 1
    assert "stale generated artifact" in result.stderr
    assert run_cli(source, "build").returncode == 0
    assert run_cli(source, "check").returncode == 0


def test_reproducible_across_hash_seeds(source):
    documents = assemble(source)
    assert assemble(source) == documents
    script = "from pathlib import Path; from mandart_catalog.export import assemble; from mandart_catalog.inventory import sha256; import json,sys; print(json.dumps({k:sha256(v) for k,v in assemble(Path(sys.argv[1])).items()}))"
    result = subprocess.run(
        [sys.executable, "-c", script, str(source)],
        cwd=ROOT,
        env={**os.environ, "PYTHONHASHSEED": "451"},
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == {k: sha256(v) for k, v in documents.items()}


@pytest.mark.parametrize(
    "mutation",
    [
        "counts",
        "reference",
        "hash",
        "url",
        "duplicates",
        "parameters",
        "location",
        "schema",
    ],
)
def test_internal_inconsistency_is_rejected(source, mutation):
    documents = assemble(source)
    catalog = records(documents)
    entry = catalog["discoveries"][0]
    if mutation == "counts":
        catalog["counts"]["definitions"] += 1
    elif mutation == "reference":
        entry["definition_asset_id"] = "absent"
    elif mutation == "hash":
        entry["definition_sha256"] = "0" * 64
    elif mutation == "url":
        entry["thumbnail"]["url"] = "wrong.png"
    elif mutation == "duplicates":
        catalog["duplicate_content_groups"] = []
    elif mutation == "parameters":
        entry["numeric_parameters"]["xCenter"] = "100"
    elif mutation == "location":
        entry["location"]["computed_region"] = "Aa01"
    else:
        catalog["accidental"] = True
    documents["catalog.json"] = encode(catalog)
    assert check(source, documents)


def test_gallery_and_diagnostic_consistency(source):
    documents = assemble(source)
    assert check(source, {**documents, "legacy-catalog.json": b"[]"})
    assert check(source, {**documents, "diagnostics.json": b"{}"})


def test_id_stays_stable_when_content_changes(source):
    path = "working/Frame.mandart"
    first = next(a for a in inventory(source) if a["path"] == path)
    write(source, path, DEFINITION + b"\n")
    second = next(a for a in inventory(source) if a["path"] == path)
    assert first["id"] == second["id"]
    assert first["sha256"] != second["sha256"]
    assert second["url"] == artwork_url(path)


def test_fixing_jpeg_filename_keeps_image_and_clears_diagnostic(source):
    old = source / "brucehjohnson/Diamonds/Diamond.png"
    old.rename(old.with_suffix(".jpg"))
    documents = assemble(source)
    assert check(source, documents) == []
    entry = next(d for d in records(documents)["discoveries"] if d["name"] == "Diamond")
    assert entry["thumbnail"]["url"].endswith("Diamond.jpg")
    assert records(documents)["counts"]["jpeg_named_png"] == 0
    assert not any(
        d["code"] == "extension-media-mismatch"
        for d in json.loads(documents["diagnostics.json"])["diagnostics"]
    )


def append_forms(source, path, forms):
    with (source / "config/annotations.toml").open("a", encoding="utf-8") as file:
        file.write(
            "\n# Human classification, independent of region\n"
            + "[discovery_annotations."
            + json.dumps(path, ensure_ascii=False)
            + "]\nforms = "
            + json.dumps(forms)
            + "\n"
        )


def test_explicit_forms_preserve_directory_evidence_and_occurrence_state(source):
    path = "brucehjohnson/Diamonds/Diamond.mandart"
    before = records(assemble(source))
    append_forms(source, path, ["Seahorses", "Diamonds"])
    documents = assemble(source)
    assert check(source, documents) == []
    assert documents == assemble(source)
    after = records(documents)
    for old, new in zip(before["discoveries"], after["discoveries"], strict=True):
        if old["id"] != occurrence_id(path):
            assert old == new  # Identical definition bytes do not propagate labels.
            continue
        assert new["annotations"]["forms"] == [
            {
                "label": "Diamonds",
                "basis": "original-directory",
                "source_path": "brucehjohnson/Diamonds",
            },
            {
                "label": "Diamonds",
                "basis": "human-assigned-configuration",
                "source_path": "config/annotations.toml",
            },
            {
                "label": "Seahorses",
                "basis": "human-assigned-configuration",
                "source_path": "config/annotations.toml",
            },
        ]
        for key in (
            "id",
            "definition_sha256",
            "definition_url",
            "thumbnail",
            "numeric_parameters",
            "location",
        ):
            assert old[key] == new[key]
        assert old["annotations"]["contributor"] == new["annotations"]["contributor"]
    assert after["source"]["annotations_sha256"] == sha256(
        (source / "config/annotations.toml").read_bytes()
    )
    assert (
        before["source"]["annotations_sha256"] != after["source"]["annotations_sha256"]
    )


def test_explicit_forms_handle_quoted_paths_and_comments(source):
    path = "denisecase/é # 100% art.mandart"
    write(source, path, DEFINITION)
    append_forms(source, path, ["Seahorses", "Swirls"])
    documents = assemble(source)
    assert check(source, documents) == []
    discovery = next(
        d for d in records(documents)["discoveries"] if d["id"] == occurrence_id(path)
    )
    assert [f["label"] for f in discovery["annotations"]["forms"]] == [
        "Seahorses",
        "Swirls",
    ]
    assert discovery["annotations"]["assigned_region"] is None
    assert discovery["location"]["computed_region"] == "Db01"


@pytest.mark.parametrize(
    "path, forms",
    [
        ("missing.mandart", ["Seahorses"]),
        ("working/Frame.png", ["Seahorses"]),
        ("working/../working/Frame.mandart", ["Seahorses"]),
        ("/working/Frame.mandart", ["Seahorses"]),
        ("working/frame.mandart", ["Seahorses"]),
        ("working/Frame.mandart", ["Unknown"]),
        ("working/Frame.mandart", ["Seahorses", "Seahorses"]),
        ("working/Frame.mandart", "Seahorses"),
        ("working/Frame.mandart", [42]),
    ],
)
def test_invalid_explicit_forms_fail_without_writing_artifacts(source, path, forms):
    append_forms(source, path, forms)
    result = run_cli(source, "build")
    assert result.returncode == 1
    assert "config/annotations.toml" in result.stderr
    assert not (source / "generated/catalog").exists()


@pytest.mark.parametrize(
    "assignment",
    [
        '[discovery_annotations."working/Frame.mandart"]\nform = ["Seahorses"]',
        '[discovery_annotations."working/Frame.mandart"]\nforms = ["Seahorses"]\nregion = "Ga01"',
        '[discovery_annotations]\n"working/Frame.mandart" = "Seahorses"',
        '[discovery_annotations."working/Frame.mandart"]\nforms = [',
    ],
)
def test_malformed_configuration_is_rejected(source, assignment):
    with (source / "config/annotations.toml").open("a", encoding="utf-8") as file:
        file.write("\n" + assignment + "\n")
    with pytest.raises(ValueError):
        assemble(source)


def test_empty_explicit_forms_keep_directory_classification(source):
    before = records(assemble(source))["discoveries"]
    append_forms(source, "brucehjohnson/Diamonds/Diamond.mandart", [])
    assert records(assemble(source))["discoveries"] == before
