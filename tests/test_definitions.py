import json
from pathlib import Path

import pytest

from mandart_catalog.definitions import Number, numeric, parse_definition, typed_tree


def test_numeric_tokens_and_unknown_fields_are_lossless():
    definition = parse_definition(
        b'{"xCenter":-0.0000,"scale":49478023249920000,"unknown":{"$number":"1","a":[1.2300e+002,true,null]}}'
    )
    assert definition["xCenter"] == "-0.0000"
    assert definition["scale"] == "49478023249920000"
    node = typed_tree(definition)["value"]["unknown"]["value"]
    assert node["$number"] == {"type": "string", "value": "1"}
    assert node["a"]["value"][0] == {"type": "number", "value": "1.2300e+002"}
    assert node["a"]["value"][1] == {"type": "boolean", "value": True}
    assert node["a"]["value"][2] == {"type": "null", "value": None}


@pytest.mark.parametrize(
    "data", [b'{"a":1,"a":2}', b'{"a":NaN}', b'{"a":Infinity}', b"[]", b"not json"]
)
def test_invalid_json_is_not_silently_repaired(data):
    with pytest.raises((ValueError, TypeError)):
        parse_definition(data)


def test_bom_and_number_string_distinction():
    value = parse_definition(b'\xef\xbb\xbf{"number":2,"text":"2"}')
    assert isinstance(value["number"], Number)
    assert not isinstance(value["text"], Number)
    with pytest.raises((ValueError, TypeError)):
        numeric(value["text"])


def test_all_frozen_web_variants():
    fixtures = Path(__file__).parent / "fixtures"
    variants = [
        parse_definition(p.read_bytes())
        for p in sorted(fixtures.glob("web-variant-*.json"))
    ]
    assert len(variants) == 3
    assert {type(v.get("mandColor")).__name__ for v in variants} == {
        "NoneType",
        "dict",
        "list",
    }
    assert any("huesEstimatedPrintPreview" not in v for v in variants)
    for v in variants:
        assert json.loads(json.dumps(typed_tree(v)))["type"] == "object"
