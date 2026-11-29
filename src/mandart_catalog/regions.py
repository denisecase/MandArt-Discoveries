"""Map geometry follows MandArtMap.png; boundary ownership is a new convention."""

from decimal import Decimal, localcontext

from .definitions import Number, numeric

EXCLUDED = "DbError2_90268339044"
METHOD = "mandart-map-decimal-v1"


def region(x: Decimal, y: Decimal) -> str | None:
    """Map exact coordinates using the documented boundary ownership convention."""
    if not x.is_finite() or not y.is_finite():
        return None
    if not Decimal("-2.25") <= x <= Decimal("0.75") or y.copy_abs() > Decimal("1.25"):
        return None
    # Enough precision even for deep-zoom coordinates arbitrarily near a boundary.
    x_exponent, y_exponent = x.as_tuple().exponent, y.as_tuple().exponent
    # Finite Decimals have integer exponents; special values were handled above.
    assert isinstance(x_exponent, int) and isinstance(y_exponent, int)
    with localcontext() as ctx:
        ctx.prec = max(
            50,
            len(x.as_tuple().digits) + abs(x_exponent) + 10,
            len(y.as_tuple().digits) + abs(y_exponent) + 10,
        )
        column = min(47, int((x + Decimal("2.25")) / Decimal("0.0625")))
        row = min(20, int(y.copy_abs() / Decimal("0.0625")) + 1)
    return f"{chr(65 + column // 4)}{'abcd'[column % 4]}{'-' if y < 0 else ''}{row:02}"


def locate(definition: dict, assigned: str | None) -> dict:
    """Keep assigned labels separate from the computed exponent-2 location."""
    exponent = definition.get("mandPowerReal", Number("2"))
    result = {
        "method": METHOD,
        "assigned_region": None if assigned == EXCLUDED else assigned,
        "assigned_source_label": assigned,
        "computed_region": None,
        "exponent": str(exponent) if isinstance(exponent, Number) else None,
        "exponent_basis": "explicit"
        if "mandPowerReal" in definition
        else "legacy-default-2",
        "hemisphere": None,
        "status": "invalid-parameters",
        "agrees": None,
    }
    if assigned == EXCLUDED:
        result["status"] = "excluded-source-folder"
        return result
    try:
        if numeric(exponent) != 2:
            result["status"] = "unsupported-exponent"
            return result
        x, y = numeric(definition.get("xCenter")), numeric(definition.get("yCenter"))
    except ValueError, TypeError:
        return result
    result["hemisphere"] = "lower" if y < 0 else "upper" if y > 0 else "axis"
    result["computed_region"] = region(x, y)
    result["status"] = "mapped" if result["computed_region"] else "outside-extent"
    if assigned is not None:
        result["agrees"] = assigned == result["computed_region"]
    return result
