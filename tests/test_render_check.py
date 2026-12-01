"""The render check reports engine failures by path, using a fake mandart-cli."""

from pathlib import Path
import subprocess

from mandart_catalog import render_check

DEFINITION = b'{"xCenter":-1.4,"yCenter":0.0,"scale":1}'


def make_tree(tmp_path):
    for name in ("a/good.mandart", "b/bad.mandart"):
        target = tmp_path / name
        target.parent.mkdir(parents=True)
        target.write_bytes(DEFINITION)


def fake_run(command, **_):
    source, output = Path(command[2]), Path(command[3])
    if source.name == "bad.mandart":
        return subprocess.CompletedProcess(command, 1, "", "Invalid MandArt JSON data")
    output.write_bytes(b"png")
    return subprocess.CompletedProcess(command, 0, "", "")


def test_reports_failing_definitions_by_path(tmp_path, monkeypatch, capsys):
    make_tree(tmp_path)
    monkeypatch.setattr(render_check.shutil, "which", lambda _: "mandart-cli")
    monkeypatch.setattr(render_check.subprocess, "run", fake_run)
    assert render_check.main(["--root", str(tmp_path)]) == 1
    error = capsys.readouterr().err
    assert "b/bad.mandart: Invalid MandArt JSON data" in error
    assert "a/good.mandart" not in error
    assert "1 of 2 failed" in error


def test_passes_when_every_definition_renders(tmp_path, monkeypatch, capsys):
    (tmp_path / "good.mandart").write_bytes(DEFINITION)
    monkeypatch.setattr(render_check.shutil, "which", lambda _: "mandart-cli")
    monkeypatch.setattr(render_check.subprocess, "run", fake_run)
    assert render_check.main(["--root", str(tmp_path)]) == 0
    assert "passed; 1 definitions rendered" in capsys.readouterr().out


def test_fails_when_engine_is_not_installed(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(render_check.shutil, "which", lambda _: None)
    assert render_check.main(["--root", str(tmp_path)]) == 1
    assert "cargo install mandart-cli" in capsys.readouterr().err
