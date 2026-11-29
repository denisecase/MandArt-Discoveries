from decimal import Decimal, localcontext

import pytest

from mandart_catalog.definitions import parse_definition
from mandart_catalog.regions import EXCLUDED, locate, region


@pytest.mark.parametrize(
    "x,y,expected",
    [
        ("-2.25", "0", "Aa01"),
        ("0.75", "1.25", "Ld20"),
        ("0.75", "-1.25", "Ld-20"),
        ("-2.25", "-1.25", "Aa-20"),
        ("-2.2500001", "0", None),
        ("0.7500001", "0", None),
        ("0", "1.2500001", None),
        ("0", "-1.2500001", None),
        ("0", "-0", "Ja01"),
        ("0", "0.0625", "Ja02"),
        ("0", "-0.0625", "Ja-02"),
        ("-2", "0", "Ba01"),
        ("-2.1875", "0", "Ab01"),
        ("0", "NaN", None),
        ("Infinity", "0", None),
    ],
)
def test_examples(x, y, expected):
    assert region(Decimal(x), Decimal(y)) == expected


def test_every_internal_vertical_boundary():
    epsilon = Decimal("1e-40")
    with localcontext() as context:
        context.prec = 60
        for i in range(1, 48):
            x = Decimal("-2.25") + i * Decimal("0.0625")
            right = f"{chr(65 + i // 4)}{'abcd'[i % 4]}01"
            left = f"{chr(65 + (i - 1) // 4)}{'abcd'[(i - 1) % 4]}01"
            assert region(x, Decimal(0)) == right
            assert region(x + epsilon, Decimal(0)) == right
            assert region(x - epsilon, Decimal(0)) == left


def test_every_horizontal_boundary_and_reflection():
    with localcontext() as context:
        context.prec = 60
        for i in range(1, 20):
            y = i * Decimal("0.0625")
            for sign in (1, -1):
                prefix = "Ja-" if sign < 0 else "Ja"
                assert region(Decimal(0), sign * y) == f"{prefix}{i + 1:02}"
                assert (
                    region(Decimal(0), sign * (y - Decimal("1e-40")))
                    == f"{prefix}{i:02}"
                )
                assert (
                    region(Decimal(0), sign * (y + Decimal("1e-40")))
                    == f"{prefix}{i + 1:02}"
                )


def test_precision_does_not_depend_on_callers_decimal_context():
    with localcontext() as context:
        context.prec = 3
        assert (
            region(Decimal("-2.0000000000000000000000000000000001"), Decimal(0))
            == "Ad01"
        )
        assert (
            region(Decimal(0), Decimal("1.250000000000000000000000000000001")) is None
        )


@pytest.mark.parametrize(
    "power,status",
    [
        ("2", "mapped"),
        ("2.00", "mapped"),
        ("3", "unsupported-exponent"),
        ('"2"', "invalid-parameters"),
    ],
)
def test_exponent(power, status):
    definition = parse_definition(
        ('{"xCenter":0,"yCenter":0,"mandPowerReal":' + power + "}").encode()
    )
    assert locate(definition, None)["status"] == status


def test_legacy_and_exclusion():
    definition = parse_definition(b'{"xCenter":0,"yCenter":0}')
    assert locate(definition, None)["exponent_basis"] == "legacy-default-2"
    result = locate(definition, EXCLUDED)
    assert result["assigned_region"] is None
    assert result["computed_region"] is None
    assert result["assigned_source_label"] == EXCLUDED


def test_historical_mapping_regression_fixture():
    # Fixed coordinates exercise the algorithm, not the evolving source inventory.
    import json
    from pathlib import Path

    cases = json.loads(
        (Path(__file__).parent / "fixtures/mapped-coordinates.json").read_bytes()
    )
    assert len(cases) == 142
    for case in cases:
        assert region(Decimal(case["x"]), Decimal(case["y"])) == case["region"]
