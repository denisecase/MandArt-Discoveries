from mandart_catalog.associations import associate
from mandart_catalog.inventory import artwork_url, inventory, media_type, occurrence_id


def image(path):
    return {"id": occurrence_id(path), "path": path, "url": artwork_url(path)}


def test_exact_pair_does_not_propagate_from_other_copies():
    images = [image("A/art.png"), image("B/art.png")]
    result = associate({"path": "A/art.mandart"}, images)
    assert result["image_id"] == occurrence_id("A/art.png")
    assert len(result["candidate_ids"]) == 2


def test_missing_and_ambiguous_candidates():
    assert associate({"path": "A/art.mandart"}, [])["status"] == "missing"
    result = associate({"path": "A/art.mandart"}, [image("B/art.png")])
    assert result["status"] == "ambiguous"
    assert result["image_id"] is None
    result = associate(
        {"path": "A/art.mandart"}, [image("A/art.png"), image("A/art.PNG")]
    )
    assert result["status"] == "ambiguous"
    assert result["image_id"] is None


def test_odd_names_are_not_rewritten():
    assert (
        associate({"path": "MandArt2.mandart"}, [image("MandArt2.png.png")])["status"]
        == "missing"
    )


def test_url_encoding_and_id_are_literal_path_based():
    path = "brucehjohnson/é #?%20 art.mandart"
    suffix = "brucehjohnson/%C3%A9%20%23%3F%2520%20art.mandart"
    assert artwork_url(path).endswith(suffix)
    assert occurrence_id(path) == "MandArt-Discoveries:" + suffix
    assert occurrence_id(path) == occurrence_id(path)


def test_inventory_ignores_outputs_and_reads_magic_bytes(tmp_path):
    (tmp_path / "x.PNG").write_bytes(b"\xff\xd8\xffJPEG")
    (tmp_path / "a.mandart").write_bytes(b"{}")
    (tmp_path / "generated").mkdir()
    (tmp_path / "generated/ignore.mandart").write_bytes(b"{}")
    assets = inventory(tmp_path)
    assert [a["path"] for a in assets] == ["a.mandart", "x.PNG"]
    assert assets[1]["media_type"] == "image/jpeg"
    assert media_type(b"\x89PNG\r\n\x1a\n") == "image/png"
    assert media_type(b"other") == "application/octet-stream"
