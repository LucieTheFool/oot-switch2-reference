"""Synthetic tests for normalize_id (no game data, no network).

Covers the acceptance criteria: zero, maximum, values above 2^53, leading
zeros, alias spellings of one ID, u32/u64 separation, and the rejections
(floats, bools, out-of-range, ambiguous text). Every accepted spelling must
round-trip losslessly through its canonical hex form.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import normalize_id as nid


class ToIntTests(unittest.TestCase):
    def test_zero(self):
        self.assertEqual(nid.to_int("0x00000000"), 0)
        self.assertEqual(nid.to_int("0"), 0)
        self.assertEqual(nid.parse_id(0)["width"], 32)

    def test_max_u32_and_u64(self):
        self.assertEqual(nid.to_int("0xFFFFFFFF"), nid.MAX_U32)
        self.assertEqual(nid.to_int("0xFFFFFFFFFFFFFFFF"), nid.MAX_U64)
        self.assertEqual(nid.width_for(nid.MAX_U32), 32)
        self.assertEqual(nid.width_for(nid.MAX_U64), 64)

    def test_above_2pow53_exact(self):
        # 2^53 + 1 is the first integer a float64 cannot hold exactly.
        v = (1 << 53) + 1
        self.assertEqual(nid.to_int(v), v)
        self.assertEqual(nid.to_int(f"0x{v:016X}"), v)
        self.assertEqual(nid.to_int(str(v), width=64), v)
        self.assertEqual(nid.width_for(v), 64)

    def test_leading_zeros_preserved_in_raw(self):
        p = nid.parse_id("0x0000000f")
        self.assertEqual(p["value"], 15)
        self.assertEqual(p["raw"], "0x0000000f")
        self.assertEqual(p["hex"], "0x0000000f")
        p16 = nid.parse_id("0x000000000000000f")
        self.assertEqual(p16["value"], 15)
        self.assertEqual(p16["width"], 32)  # width follows the value
        self.assertEqual(p16["raw"], "0x000000000000000f")
        self.assertEqual(p16["hex"], "0x0000000f")

    def test_aliases_normalise_identically(self):
        forms = ["0x00C0A2F6", "0X00c0a2f6", "0x00C0_A2F6", "00c0a2f6",
                 "12624630", 12624630, "0x0000000000C0A2F6"]
        vals = {nid.to_int(f) for f in forms}
        self.assertEqual(vals, {0x00C0A2F6})
        hexes = {nid.parse_id(f)["hex"] for f in forms}
        self.assertEqual(hexes, {"0x00c0a2f6"})

    def test_u32_u64_do_not_collide(self):
        # Same digits, different widths: distinct canonical forms.
        small = nid.to_hex(0xDEADBEEF)          # u32
        padded = nid.to_hex(0xDEADBEEF, width=64)
        self.assertEqual(small, "0xdeadbeef")
        self.assertEqual(padded, "0x00000000deadbeef")
        self.assertEqual(nid.width_for(0xDEADBEEF), 32)
        self.assertEqual(nid.width_for(0x1DEADBEEF), 64)
        # 9 hex digits cannot be a u32.
        with self.assertRaises(nid.IdError):
            nid.to_int("0x1DEADBEEF", width=32)

    def test_explicit_width_assertion(self):
        self.assertEqual(nid.to_int("0xFFFFFFFF", width=32), nid.MAX_U32)
        with self.assertRaises(nid.IdError):
            nid.to_int("0xFFFFFFFF", width=64)  # value is u32, asked u64
        with self.assertRaises(nid.IdError):
            nid.to_int(5, width=64)

    def test_decimal_and_hex_agree(self):
        self.assertEqual(nid.to_int("18446744073709551615"),
                         nid.to_int("0xFFFFFFFFFFFFFFFF"))

    def test_long_unprefixed_hex_rejected(self):
        # Ambiguous: hex letters without 0x and longer than u32.
        with self.assertRaises(nid.IdError):
            nid.to_int("deadbeefcafe1234")

    def test_rejects_floats_bools_and_ranges(self):
        for bad in (3.0, 1e3, 0.5, True, False, -1, "0xFFFFFFFFFFFFFFFFF",
                    "0x" + "F" * 17, "", "  ", "0x", "+5", "0x12g4",
                    "12_34_56", "_12", "12_", None, [1], {"a": 1}):
            with self.assertRaises(nid.IdError, msg=repr(bad)):
                nid.to_int(bad)

    def test_int_float_bool_type_error(self):
        for bad in (3.0, True, False):
            with self.assertRaises(nid.IdError):
                nid.to_hex(bad)
            with self.assertRaises(nid.IdError):
                nid.width_for(bad)


class RoundTripTests(unittest.TestCase):
    CASES = [
        "0x00000000", "0", "0xFFFFFFFF", "0xFFFFFFFFFFFFFFFF",
        "0x00C0A2F6", "0x02974596F92CF377", "0x0000000000000001",
        str((1 << 53) + 1), f"0x{(1 << 53) + 1:016X}",
        "0x00000000deadbeef", "12624630", "0000000f",
    ]

    def test_roundtrip_identity(self):
        for c in self.CASES:
            p = nid.roundtrip(c)
            self.assertEqual(nid.to_int(p["hex"], width=p["width"]),
                             nid.to_int(c))
            self.assertEqual(nid.to_hex(nid.to_int(p["hex"]), p["width"]),
                             p["hex"])

    def test_int_roundtrip(self):
        for v in (0, 1, nid.MAX_U32, nid.MAX_U64, (1 << 53), (1 << 53) + 1):
            p = nid.roundtrip(v)
            self.assertEqual(p["value"], v)
            self.assertEqual(nid.to_int(p["hex"], width=p["width"]), v)

    def test_canonical_hex_stable_across_aliases(self):
        for alias in ("0X00C0_A2F6", "00c0a2f6", "12624630", 12624630):
            self.assertEqual(nid.parse_id(alias)["hex"],
                             nid.parse_id("0x00C0A2F6")["hex"])

    def test_raw_spelling_preserved(self):
        self.assertEqual(nid.parse_id(" 0x000f ")["raw"], " 0x000f ")


class ScriptTests(unittest.TestCase):
    def test_main_ok_and_fail(self):
        self.assertEqual(nid.main(["prog", "0x0000000f"]), 0)
        self.assertEqual(nid.main(["prog", "not-an-id"]), 1)


if __name__ == "__main__":
    unittest.main()