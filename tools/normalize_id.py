#!/usr/bin/env python3
"""Lossless unsigned identifier normalisation and round-tripping (stdlib only).

Remake save data spells the same unsigned ID in several ways: fixed-width
hex strings in key files ("0x02974596F92CF377", sometimes uppercase,
sometimes with 0X or an inner underscore), plain decimal text in exported
tables, and JSON numbers -- 32-bit hashes as ints and 64-bit keys as ints
that exceed 2^53 and therefore survive only as exact Python integers.

This module normalises any of those spellings to a canonical value WITHOUT
loss:

  * the numeric value, as an exact Python int;
  * the raw spelling it came from (the string, untouched);
  * the width it belongs to (32-bit or 64-bit);
  * a canonical hex form, zero-padded to the width (8 or 16 digits).

Two spellings of the same numeric ID -- "0x00C0A2F6", "00c0a2f6", the decimal
text "12601078" and the JSON int 12601078 -- normalise to the same value and
to the same canonical hex. Width is decided by the value alone, so the u32
and u64 ranges never collide; zero-padding a small value into a wider field
is accepted and the padded spelling is kept verbatim in parse_id()'s "raw"
field.

Rejected (always with ValueError, subclass IdError):

  * floats of any kind (JSON `3.0`, `1e3`, Python floats) -- no silent
    rounding through binary floating point;
  * booleans (JSON true/false) -- not numbers here;
  * negative or empty numbers, "+"-prefixed text;
  * values above the 64-bit maximum (u64 overflow) or above the 32-bit
    maximum when a u32 width was explicitly requested;
  * non-digit characters beyond one optional "0x"/"0X" prefix and one
    optional underscore separator.

Round-trip guarantees (all tested):

  * to_hex(value, width) -> to_int(to_hex(...)) is the identity, for u32 and
    u64 alike, including 0, 2^53, 2^64-1 and values with leading zeros in
    their original spelling;
  * the canonical hex of any accepted spelling equals the canonical hex of
    the numeric value, regardless of the spelling's own case or width;
  * decimal text and JSON ints of the same value normalise identically.

Usage as a library:

    import normalize_id as nid
    v = nid.to_int("0x00C0A2F6")            # 12624630, width 32
    w = nid.to_int("0x02974596F92CF377")    # width 64 (16 digits)
    nid.to_hex(v)                           # "0x00c0a2f6" (8 digits)
    nid.to_hex(w)                           # "0x02974596f92cf377" (16 digits)
    nid.parse_id(1 << 53)                   # {"value":..., "width":64, ...}

Usage as a script (one ID per line, prints canonical JSON per input):

    python3 tools/normalize_id.py ID [ID ...]

Exit status 0 only when every ID normalises; errors are printed per input.
"""

MAX_U32 = 0xFFFFFFFF
MAX_U64 = (1 << 64) - 1


class IdError(ValueError):
    """Raised when an identifier spelling cannot be normalised losslessly."""


def _strip(text):
    """Return the digit part of a string spelling, validated, lower-cased.

    Accepts an optional "0x"/"0X" prefix, optional single underscore
    separators, and otherwise only ASCII hex digits (either case). Raises
    IdError on anything else.
    """
    if not isinstance(text, str):
        raise IdError(f"not a string: {text!r}")
    s = text.strip()
    if not s:
        raise IdError("empty identifier")
    if s[:2].lower() == "0x":
        s = s[2:]
    if not s:
        raise IdError(f"prefix with no digits: {text!r}")
    # Collapse one underscore separator ("1_23" style); reject the rest.
    if "_" in s:
        parts = s.split("_")
        if len(parts) != 2 or not parts[0] or not parts[1]:
            raise IdError(f"bad underscore grouping: {text!r}")
        s = parts[0] + parts[1]
    for c in s:
        if c not in "0123456789abcdefABCDEF":
            raise IdError(f"non-hex character in {text!r}: {c!r}")
    return s.lower()


def width_for(value):
    """Return 32 or 64: the narrowest fixed width that holds `value`.

    Raises IdError for negatives and for values above the u64 maximum.
    """
    if isinstance(value, bool) or not isinstance(value, int):
        raise IdError(f"not an int (float/bool rejected): {value!r}")
    if value < 0:
        raise IdError(f"negative value: {value}")
    if value > MAX_U64:
        raise IdError(f"above u64 maximum: {value}")
    return 32 if value <= MAX_U32 else 64


def to_int(text, width=None):
    """Normalise a hex string, decimal string or JSON int to an exact int.

    Accepts: "0x..." hex strings (either case, optional underscore), plain
    decimal digit strings, and Python ints (never bools, never floats).
    `width` (32 or 64) optionally asserts the expected width: the value must
    then fit that width (a u32 request also caps at 0xFFFFFFFF).

    Without `width`, the spelling determines only acceptance (unprefixed hex
    longer than u32 is ambiguous and rejected); the width class is always
    decided by the value: at most 0xFFFFFFFF is u32, above that is u64.
    Zero-padding a small value into a 16-digit field is accepted and the
    padded spelling is kept verbatim in parse_id()'s "raw" field.
    """
    if isinstance(text, bool) or not isinstance(text, (int, str)):
        raise IdError(f"not an int or string (float/bool rejected): {text!r}")
    if isinstance(text, int):
        value = text
        w = width_for(value)
        if width is not None and w != width:
            raise IdError(f"int {value} is u{w}, not u{width}")
        return value
    s = text.strip()
    prefixed = s[:2].lower() == "0x"
    digits = _strip(s)
    if prefixed:
        value = int(digits, 16)
        w = width_for(value)
    elif digits.isdigit():
        # Plain digit text is always decimal (Clawshot-style decimal strings,
        # and JSON ints serialised as text); no width or length cap beyond
        # the u64 range itself.
        value = int(digits, 10)
        w = width_for(value)
    else:
        # Contains hex letters but no prefix: still a hex hash spelling.
        if len(digits) > 8:
            raise IdError(
                f"unprefixed hex longer than u32 is ambiguous: {s!r}")
        value = int(digits, 16)
        w = 32
    if width is not None and width not in (32, 64):
        raise IdError(f"unknown width: {width!r}")
    if width is not None and w != width:
        raise IdError(f"{s!r} is u{w}, not u{width}")
    return value


def to_hex(value, width=None):
    """Render an unsigned ID as canonical fixed-width lowercase hex.

    Width defaults to the narrowest holding width (8 digits for u32, 16 for
    u64) and may be set explicitly to 64 to pad a u32 value with leading
    zeros (the wide-field spelling); an explicit 32 caps the value at
    0xFFFFFFFF. The result always carries the "0x" prefix and the full digit
    count, so round-tripping through to_int() is lossless.
    """
    if isinstance(value, bool) or not isinstance(value, int):
        raise IdError(f"not an int (float/bool rejected): {value!r}")
    w = width_for(value)
    if width is None:
        width = w
    if width not in (32, 64):
        raise IdError(f"unknown width: {width!r}")
    if w == 32 and width == 64:
        pass  # padding a u32 into the wide field: allowed
    elif w != width:
        raise IdError(f"value {value:#x} is u{w}, not u{width}")
    digits = 8 if width == 32 else 16
    return f"0x{value:0{digits}x}"


def parse_id(value, width=None):
    """Full normalisation of one identifier spelling into a dict.

    Keys: "value" (int), "width" (32 or 64), "raw" (the input spelling,
    untouched; str(value) for ints), "hex" (canonical fixed-width form).
    Raises IdError on any rejected spelling.
    """
    v = to_int(value, width=width)
    w = width_for(v) if width is None else width
    raw = value if isinstance(value, str) else str(value)
    return {"value": v, "width": w, "raw": raw, "hex": to_hex(v, w)}


def roundtrip(value, width=None):
    """Assert and return the round-trip result for one identifier.

    to_hex(to_int(x)) must parse back to x and reproduce x's canonical hex.
    Returns parse_id(value) on success; raises IdError otherwise.
    """
    parsed = parse_id(value, width=width)
    again = to_int(parsed["hex"], width=parsed["width"])
    if again != parsed["value"]:
        raise IdError(f"round-trip mismatch: {parsed!r} -> {again}")
    if to_hex(again, parsed["width"]) != parsed["hex"]:
        raise IdError(f"hex round-trip mismatch: {parsed!r}")
    return parsed


def main(argv):
    import json
    ok = True
    for arg in argv[1:]:
        try:
            print(json.dumps(roundtrip(arg), separators=(",", ":")))
        except IdError as e:
            ok = False
            print(f"{arg}: {e}")
    return 0 if ok else 1


if __name__ == "__main__":
    import sys
    sys.exit(main(sys.argv))