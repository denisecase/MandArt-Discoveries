"""Retain every JSON field and numeric token without binary-float conversion."""

from decimal import Decimal, DecimalException
import json


class Number(str):
    """Original JSON number spelling, distinguished from a JSON string."""


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def _invalid_constant(value):
    raise ValueError(f"Non-JSON numeric constant: {value}")


def parse_definition(data: bytes) -> dict:
    """Parse a JSON object while retaining every numeric token exactly."""
    value = json.loads(
        data.decode("utf-8-sig"),
        parse_int=Number,
        parse_float=Number,
        parse_constant=_invalid_constant,
        object_pairs_hook=_object,
    )
    if not isinstance(value, dict):
        raise TypeError("Definition must be a JSON object")
    return value


def typed_tree(value):
    """Typed nodes avoid collisions with unknown fields such as '$number'."""
    if isinstance(value, Number):
        return {"type": "number", "value": str(value)}
    if isinstance(value, dict):
        return {"type": "object", "value": {k: typed_tree(v) for k, v in value.items()}}
    if isinstance(value, list):
        return {"type": "array", "value": [typed_tree(v) for v in value]}
    if value is None:
        return {"type": "null", "value": None}
    return {"type": "boolean" if isinstance(value, bool) else "string", "value": value}


def numeric(value):
    """Convert an original numeric token to an exact Decimal."""
    if not isinstance(value, Number):
        raise TypeError("Expected a JSON number")
    try:
        return Decimal(value)
    except DecimalException as error:
        raise ValueError("Number outside Decimal representation limits") from error
