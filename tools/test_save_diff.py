"""Tests for save_diff using tiny synthetic containers (no real saves)."""
import json, struct, tempfile, unittest
from pathlib import Path
import save_diff as s

KIND = 0xA3DB7114


def build(sections, bool64=(), kind=KIND):
    """sections: {type_name: [(hash, value)]}; value is raw bytes for offset types."""
    recs, data = [], []
    for tid, t in enumerate(s.TYPES[:-1]):
        if tid: recs.append((0, tid))
        for h, v in sections.get(t, []):
            recs.append((h, v))
    recs.append((0, 32))
    recs.append((kind, None))
    ds = 0x28 + 8 * len(recs)
    out, pos = [], ds
    for i, (h, v) in enumerate(recs):
        if v is None:
            continue
    # second pass: assign offsets
    body, table, pos = b"", b"", ds
    tid = 0
    sec_of = {}
    for t, items in sections.items():
        for h, _ in items: sec_of[h] = t
    for h, v in recs:
        if h == 0 or (h != kind and sec_of.get(h) in s.INLINE):
            table += struct.pack("<II", h, v & 0xFFFFFFFF)
        elif h == kind and v is None:
            if bool64:
                table += struct.pack("<II", h, pos + len(body))
                body += b"".join(struct.pack("<Q", k) for k in sorted(bool64)) + struct.pack("<Q", 0)
            else:
                table += struct.pack("<II", h, 0)
        else:
            table += struct.pack("<II", h, pos + len(body))
            body += v
    return struct.pack("<III", s.MAGIC, 0x2D80EB, ds) + bytes(0x1C) + table + body


def f32(x): return struct.unpack("<I", struct.pack("<f", x))[0]
def arr(fmt, xs): return struct.pack("<I", len(xs)) + b"".join(struct.pack(fmt, x) for x in xs)
def str64(t): return t.encode().ljust(64, b"\0")


def sample(life=12, flag=False, vec=(1., 2., 3.), name="Link", blob=b"abc", b64=(5,), i64=7, arr_=(1, 2, 3)):
    return build({
        "Bool": [(0xA1, 1 if flag else 0)],
        "Int": [(0xB1, life)],
        "Float": [(0xC1, f32(1.5))],
        "Enum": [(0xD1, s.murmur3_32("Normal"))],
        "IntArray": [(0xE1, arr("<i", arr_))],
        "BoolArray": [(0xE2, struct.pack("<II", 3, 0b101))],
        "Vector3": [(0xF1, struct.pack("<3f", *vec))],
        "String64": [(0xF2, str64(name))],
        "Binary": [(0xF3, struct.pack("<I", len(blob)) + blob)],
        "Int64": [(0xF4, struct.pack("<q", i64))],
        "UInt64": [(0xF5, struct.pack("<Q", 2**40))],
    }, b64)


class T(unittest.TestCase):
    def test_murmur(self):
        self.assertEqual(s.murmur3_32(""), 0)
        self.assertEqual(s.murmur3_32("foo"), 0xF6A5C420)
        self.assertEqual(s.murmur3_32("AttackByWeapon"), 0xB58C29C3)

    def test_parse_no_warnings(self):
        p = s.parse(sample())
        self.assertEqual(p["warnings"], [])
        self.assertEqual(p["kind"], KIND)
        self.assertEqual(p["entries"][0xE2], ("BoolArray", [True, False, True]))
        self.assertEqual(p["entries"][0xF2], ("String64", "Link"))
        self.assertEqual(p["bool64"], {5})

    def test_identical_has_no_changes(self):
        p = s.parse(sample())
        d = s.diff(p, s.parse(sample()), {}, {})
        self.assertEqual((d["changes"], d["bool64Changes"]), ([], []))

    def test_every_type_diff(self):
        a = s.parse(sample())
        b = s.parse(sample(life=11, flag=True, vec=(1., 2., 4.), name="Epona", blob=b"abcd",
                           b64=(5, 9), i64=8, arr_=(1, 9, 3, 4)))
        names = {0xB1: {"name": "Player.Life", "confidence": "confirmed", "source": "x"}}
        d = s.diff(a, b, names, {9: {"label": "Somewhere", "confidence": "likely", "drives": ["x.y"]}}, "open chest")
        by = {c["key"]: c for c in d["changes"]}
        self.assertEqual(set(by), {"0x000000A1", "0x000000B1", "0x000000E1", "0x000000F1",
                                   "0x000000F2", "0x000000F3", "0x000000F4"})
        self.assertEqual((by["0x000000B1"]["before"], by["0x000000B1"]["after"]), (12, 11))
        self.assertEqual(by["0x000000B1"]["name"], "Player.Life")
        self.assertEqual(len(by["0x000000E1"]["elements"]), 2)
        self.assertEqual(by["0x000000F3"]["after"]["size"], 4)
        self.assertEqual(by["0x000000F4"]["type"], "Int64")
        self.assertEqual([c["key"] for c in d["bool64Changes"]], ["0x0000000000000009"])
        self.assertEqual(d["bool64Changes"][0]["name"], "Somewhere")
        self.assertIn("open chest", d["changes"][0]["evidence"])
        self.assertIn("Player.Life", by["0x000000B1"]["evidence"])
        self.assertIn("0x000000B1", s.render_text(d))
        json.dumps(d)

    def test_bool64_cleared_and_kind_mismatch(self):
        a = s.parse(sample(b64=(5, 6)))
        b = s.parse(sample(b64=(6,)))
        self.assertEqual(s.diff(a, b, {}, {})["bool64Changes"][0]["status"], "cleared")
        c = s.parse(build({}, kind=0xA60BA395))
        with self.assertRaises(s.SaveError): s.diff(a, c, {}, {})

    def test_bad_input(self):
        with self.assertRaises(s.SaveError): s.parse(b"\0" * 64)
        with self.assertRaises(s.SaveError): s.parse(b"x")

    def test_names_tsv_and_cli(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "a.sav").write_bytes(build({"Bool": [(s.murmur3_32("IsGet.Test"), 0)]}))
            (d / "b.sav").write_bytes(build({"Bool": [(s.murmur3_32("IsGet.Test"), 1)]}))
            (d / "n.tsv").write_text("hash\tname\n0\tIsGet.Test\n", encoding="utf-8")
            n = s.load_names(names_tsv=d / "n.tsv")
            self.assertEqual(n[s.murmur3_32("IsGet.Test")]["name"], "IsGet.Test")
            import io, contextlib
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = s.main([str(d / "a.sav"), str(d / "b.sav"), "--names", str(d / "n.tsv"), "--json"])
            self.assertEqual(rc, 0)
            out = json.loads(buf.getvalue())
            self.assertEqual(out["changes"][0]["name"], "IsGet.Test")

    def test_repo_names_load(self):
        n = s.load_names()
        self.assertEqual(n[0x00B44241]["name"], "IsGet.Item_NayruLove")


if __name__ == "__main__":
    unittest.main()
