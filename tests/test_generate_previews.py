"""Preview generation targets only definitions without images, using a fake engine."""

import json
from pathlib import Path
import struct
import subprocess
from urllib.parse import quote

from mandart_catalog import generate_previews

DEFINITION = b'{"xCenter":-1.4,"yCenter":0.0,"scale":1}'


def png(width=4, height=3):
    return (
        b"\x89PNG\r\n\x1a\n"
        + struct.pack(">I", 13)
        + b"IHDR"
        + struct.pack(">II", width, height)
    )


def make_tree(tmp_path, missing=("b/Frame70.mandart",), paired=("a/Good.mandart",)):
    discoveries = []
    for path in (*missing, *paired):
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(DEFINITION)
        image = None if path in missing else "image"
        discoveries.append(
            {
                "definition_asset_id": f"MandArt-Discoveries:{quote(path, safe='/')}",
                "thumbnail": {"image_id": image},
            }
        )
    catalog = tmp_path / "generated/catalog/catalog.json"
    catalog.parent.mkdir(parents=True)
    catalog.write_text(json.dumps({"discoveries": discoveries}), encoding="utf-8")


def fake_run(command, **_):
    if command[1] == "--version":
        return subprocess.CompletedProcess(command, 0, "mandart-cli 9.9.9\n", "")
    Path(command[3]).write_bytes(png())
    return subprocess.CompletedProcess(command, 0, "", "")


def install(monkeypatch, run=fake_run):
    monkeypatch.setattr(generate_previews.shutil, "which", lambda _: "mandart-cli")
    monkeypatch.setattr(generate_previews.subprocess, "run", run)


def test_generates_only_missing_and_records_provenance(tmp_path, monkeypatch, capsys):
    make_tree(tmp_path)
    install(monkeypatch)
    assert generate_previews.main(["--root", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert (tmp_path / "previews/b__Frame70.png").is_file()
    assert not (tmp_path / "previews/a__Good.png").exists()
    assert not list((tmp_path / "previews").glob("*.partial.png"))
    entry = json.loads((tmp_path / "previews/previews.json").read_text())[
        "b/Frame70.mandart"
    ]
    assert (entry["engine"], entry["width"], entry["height"]) == (
        "mandart-cli 9.9.9",
        4,
        3,
    )
    assert '"b/Frame70.mandart" = "previews/b__Frame70.png"' in out


def test_existing_preview_is_not_regenerated(tmp_path, monkeypatch):
    make_tree(tmp_path)
    (tmp_path / "previews").mkdir()
    (tmp_path / "previews/b__Frame70.png").write_bytes(png())

    def refuse(command, **_):
        raise AssertionError("engine must not run")

    install(monkeypatch, refuse)
    assert generate_previews.main(["--root", str(tmp_path)]) == 0


def test_failed_render_is_reported_and_leaves_no_file(tmp_path, monkeypatch, capsys):
    make_tree(tmp_path)

    def failing(command, **_):
        if command[1] == "--version":
            return fake_run(command)
        return subprocess.CompletedProcess(command, 1, "", "Invalid MandArt JSON data")

    install(monkeypatch, failing)
    assert generate_previews.main(["--root", str(tmp_path)]) == 1
    assert "b/Frame70.mandart: Invalid MandArt JSON data" in capsys.readouterr().err
    assert not (tmp_path / "previews/b__Frame70.png").exists()


def test_dry_run_writes_nothing(tmp_path, capsys):
    make_tree(tmp_path)
    assert generate_previews.main(["--root", str(tmp_path), "--dry-run"]) == 0
    assert "1 of 1 to generate" in capsys.readouterr().out
    assert not (tmp_path / "previews").exists()


def test_nothing_missing_needs_no_engine(tmp_path, monkeypatch, capsys):
    make_tree(tmp_path, missing=())
    monkeypatch.setattr(generate_previews.shutil, "which", lambda _: None)
    assert generate_previews.main(["--root", str(tmp_path)]) == 0
    assert "no definitions are missing" in capsys.readouterr().out


def test_definition_paths_with_spaces_are_decoded(tmp_path, monkeypatch):
    make_tree(tmp_path, missing=("c/My Art.mandart",), paired=())
    install(monkeypatch)
    assert generate_previews.main(["--root", str(tmp_path)]) == 0
    assert (tmp_path / "previews/c__My Art.png").is_file()
