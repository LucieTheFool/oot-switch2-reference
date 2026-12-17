#!/usr/bin/env python3
"""Tests for tools/live_probe.py against a synthetic address space (no process, no game data).

Run from the repo root: python tools/test_live_probe.py
"""
import os, re, struct, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import live_probe as lp
import save_diff

G = 0x1000_0000_0000          # hookshot guest base
MAIN_G = 0x80020000
MAIN = G + MAIN_G
HEAP_G = 0x10_0000_0000       # guest heap
HEAP = G + HEAP_G
SMALL = {"Bool": 40, "Int": 20, "Enum": 8, "String64": 3, "Int64": 5}
VT = {"Bool": 0x84C20658, "Int": 0x84C20700, "Enum": 0x84C20800, "String64": 0x84C20900, "Int64": 0x84C20A00}


def put_u64(m, a, v): m.write(a, struct.pack("<Q", v))
def put_u32(m, a, v): m.write(a, struct.pack("<I", v & 0xFFFFFFFF))


def build_world(profile_guest_base=G, main_base=MAIN, heap=HEAP, ident=False):
    """Synthetic memory with the main-module pointer variables, a clock, an event manager, a scene and five tables."""
    m = lp.SyntheticMem()
    gb = 0 if ident else G
    def gp(host): return host - gb  # host -> guest pointer value
    wm, clock, helper = heap + 0x100000, heap + 0x101000, heap + 0x102000
    em, sm, scene = heap + 0x103000, heap + 0x104000, heap + 0x105000
    put_u64(m, main_base + lp.OFF_WORLD_MGR, gp(wm))
    put_u64(m, wm + lp.WORLD_CLOCK, gp(clock))
    put_u64(m, clock, 0x84B00000)
    put_u64(m, clock + lp.CLOCK_HELPER, gp(helper))
    m.write(helper + 9, bytes([2]))                   # byte9 bit1 set -> sub-clock at +0x58
    put_u32(m, helper + 0x08, 3600); put_u32(m, helper + 0x0C, 4); put_u32(m, helper + 0x58, 7200); put_u32(m, helper + 0x28, 111)
    put_u64(m, main_base + lp.OFF_EVENT_MGR, gp(em))
    put_u32(m, em + 0xB8, (1 << 14) | 5); put_u32(m, em + 0x3C, 12); put_u32(m, em + 0x40, 0xFFFFFFFF)
    put_u64(m, main_base + lp.OFF_SCENE_MGR, gp(sm))
    put_u64(m, sm + 0x1F0, gp(scene)); put_u64(m, scene, 0x84B00100); put_u32(m, scene + 0x50, 32)
    return m, dict(clock=clock, helper=helper, em=em, scene=scene, wm=wm, sm=sm)


def add_table(m, typ, base, hashes_values, shift_map=0x1000, idx0=0):
    """Records at `base` (host); hash map {hash, index} in the bytes before it. Returns the start address."""
    stride, voff, _ = lp.LAYOUTS[typ]
    n = len(hashes_values)
    for i, (h, v) in enumerate(hashes_values):
        a = base + i * stride
        put_u64(m, a, VT[typ])
        if typ == "Bool":
            m.write(a + 0x16, bytes([1 if v else 0, 1 if v else 0]))
        elif typ == "Int":
            put_u32(m, a + 0x1C, v); put_u32(m, a + 0x20, v)
        elif typ == "Enum":
            put_u32(m, a + 0x1C, v); put_u32(m, a + 0x20, v)
        elif typ == "Int64":
            m.write(a + 0x20, struct.pack("<qq", v, v))
        elif typ == "String64":
            m.write(a + 0x74, v.encode().ljust(64, b"\0"))
        m.write(base - shift_map + i * 8, struct.pack("<II", h, i))   # map entry, 8 bytes each
    return base


class TestHash(unittest.TestCase):
    def test_murmur_matches_save_diff(self):
        for t in ("IsVisitLocation.LostWood", "PlayerStatus.CurrentRupee", "Complete", "x", ""):
            self.assertEqual(lp.murmur3_32(t), save_diff.murmur3_32(t))

    def test_known_hashes(self):
        self.assertEqual(lp.H("PlayerStatus.CurrentRupee"), 0xA77921D7)
        self.assertEqual(lp.H("Complete"), lp.COMPLETE)
        self.assertEqual(lp.H("IsVisitLocation.LostWood"), 0xBD536912)
        self.assertEqual(lp.H("Step_Meet_GreatFairy"), lp.CHALLENGE_STEPS["Meet_GreatFairy"])
        self.assertEqual(lp.H("Npc_TimeSignal.Hour"), 0x20DE11CA)

    def test_default_keys(self):
        ks = lp.default_keys()
        self.assertEqual(len([k for k in ks if k[2].startswith("IsVisitLocation.")]), 36)
        self.assertEqual(len([k for k in ks if k[2].startswith("Step_")]), 20)
        self.assertEqual(len(set((h, t) for h, t, _ in ks)), len(ks))
        self.assertIn((0x9004BD5A, "Int64", "GUESS Hero of Historic Battles"), ks)

    def test_parse_key_arg(self):
        self.assertEqual(lp.parse_key_arg("0x9004BD5A:Int64")[:2], (0x9004BD5A, "Int64"))
        self.assertEqual(lp.parse_key_arg("PlayerStatus.Life:Int")[0], 0x31AB5580)
        with self.assertRaises(ValueError):
            lp.parse_key_arg("nonsense")
        with self.assertRaises(ValueError):
            lp.parse_key_arg("a:Float")


class TestReadOnly(unittest.TestCase):
    def test_only_read_rights(self):
        self.assertEqual(lp.ACCESS_MASK, 0x1010)
        with open(lp.__file__, encoding="utf-8") as fh:
            src = fh.read()
        code = "\n".join(l for l in src.splitlines() if not l.lstrip().startswith("#"))
        # strip docstrings/comments that mention the words in negative form
        for bad in (r"WriteProcessMemory\s*[\.\(]", r"PROCESS_VM_WRITE\s*=", r"PROCESS_VM_OPERATION\s*=",
                    r"VirtualProtectEx", r"VirtualAllocEx", r"CreateRemoteThread", r"SuspendThread", r"DebugActiveProcess",
                    r"PROCESS_ALL_ACCESS"):
            self.assertIsNone(re.search(bad, code), bad)

    def test_synthetic_mem_has_no_write_to_process(self):
        self.assertFalse(hasattr(lp.ProcessMemory, "write"))


class TestChains(unittest.TestCase):
    def test_hookshot_chains(self):
        m, a = build_world()
        p = lp.PROFILES["hookshot"]
        self.assertEqual(p.main_host, MAIN)
        clk = lp.read_clock(m, p, MAIN)
        self.assertTrue(clk["ok"])
        self.assertEqual(clk["state"], a["clock"]); self.assertEqual(clk["helper"], a["helper"])
        c = clk["candidates"]["helper"]
        self.assertEqual(c["u32@+0x08"], 3600); self.assertEqual(c["u32@selected(+0x28/+0x58 by byte9 bit1)"], 7200)
        sec = lp.clock_seconds_candidates(clk)
        self.assertEqual(sec["helper.u32@+0x08"], 3600)
        self.assertEqual(sec["helper.u32@selected(+0x28/+0x58 by byte9 bit1)"], 7200)
        ev = lp.read_event(m, p, MAIN)
        self.assertEqual(ev["flags@+0xB8"], "0x00004005"); self.assertTrue(ev["bit14(event started)"])
        self.assertFalse(ev["bit11(refuse new)"]); self.assertEqual(ev["index@+0x3C"], 12); self.assertEqual(ev["index@+0x40"], -1)
        sc = lp.read_scene(m, p, MAIN)
        self.assertEqual(sc["scene"], a["scene"]); self.assertEqual(sc["scene_u32@+0x50(component count)"], 32)

    def test_rekarina_identity_mapping(self):
        base = 0x70_0000_0000
        m, a = build_world(main_base=base, heap=0x2_0000_0000, ident=True)
        p = lp.PROFILES["rekarina"]
        self.assertEqual(p.main_host, base)
        self.assertEqual(lp.read_clock(m, p, base)["state"], a["clock"])
        self.assertEqual(lp.read_event(m, p, base)["index@+0x3C"], 12)

    def test_bad_main_base_reports_not_crashes(self):
        m, _ = build_world()
        p = lp.PROFILES["hookshot"]
        wrong = MAIN + 0x10000
        self.assertFalse(lp.read_clock(m, p, wrong)["ok"])
        self.assertFalse(lp.read_event(m, p, wrong)["ok"])
        self.assertIn("note", lp.read_clock(m, p, wrong))

    def test_fritchii_without_bases_skips_chains(self):
        m, _ = build_world()
        s = lp.snapshot(m, lp.PROFILES["fritchii"], lp.PROFILES["fritchii"].main_host, {}, [])
        self.assertIn("note", s); self.assertNotIn("clock", s)


class TestTables(unittest.TestCase):
    def setUp(self):
        self.m, self.a = build_world()
        self.keys = lp.default_keys()
        self.stage_h = 0x1D6189DA
        # tables with distinct vtables, in the heap window, far enough apart for the maps
        bools = [(lp.H("IsVisitLocation." + n), i % 2 == 0) for i, n in enumerate(lp.VISIT_LOCATIONS)]
        bools += [(0x1000 + i, False) for i in range(10)]
        self.t_bool = add_table(self.m, "Bool", HEAP + 0x200000, bools)
        ints = [(0xA77921D7, 250), (0x31AB5580, 12), (0xFBE01DA1, 48)] + [(0x2000 + i, i) for i in range(30)]
        self.t_int = add_table(self.m, "Int", HEAP + 0x300000, ints)
        enums = [(lp.CHALLENGE_STEPS["Meet_GreatFairy"], lp.COMPLETE), (lp.CHALLENGE_STEPS["AllSage"], 0x1234)] + [(0x3000 + i, i) for i in range(8)]
        self.t_enum = add_table(self.m, "Enum", HEAP + 0x400000, enums)
        strs = [(self.stage_h, "LostWood_Child"), (0x4001, "a"), (0x4002, "b")]
        self.t_str = add_table(self.m, "String64", HEAP + 0x500000, strs, shift_map=0x400)
        i64 = [(0xF7CB0EE2, 1234), (0x9004BD5A, 3), (0x15EA6AA2, 17)] + [(0x5000 + i, i) for i in range(4)]
        self.t_i64 = add_table(self.m, "Int64", HEAP + 0x600000, i64)
        self.p = lp.PROFILES["hookshot"]
        self.wanted = lp.wanted_by_type(self.keys)

    def sweep(self):
        return lp.pick_tables(lp.sweep_tables(self.m, self.p, self.wanted, mins=SMALL, windows=[(HEAP, HEAP + 0x800000)],
                                              chunk=0x100000, overlap=0x40000), self.wanted)

    def test_find_runs(self):
        buf = struct.pack("<Q", 7) + b"\0" * 16
        run = b"".join(struct.pack("<Q", 7) + b"\1" * 16 for _ in range(6))
        found = lp.find_runs_in_buffer(b"\x55" * 16 + run + b"\x66" * 24, 0x1000, 0x18, 4, (1, 99), 7)
        self.assertEqual(found, [(0x1010, 6)])
        self.assertEqual(lp.find_runs_in_buffer(run, 0, 0x18, 7, (1, 99), 7), [])
        self.assertEqual(lp.find_runs_in_buffer(buf, 0, 0x18, 2, (1, 99), 7), [])

    def test_sweep_finds_every_table(self):
        t = self.sweep()
        self.assertEqual(t["Bool"].start, self.t_bool); self.assertEqual(t["Bool"].vtable, VT["Bool"])
        self.assertEqual(t["Int"].start, self.t_int); self.assertEqual(t["Enum"].start, self.t_enum)
        self.assertEqual(t["String64"].start, self.t_str); self.assertEqual(t["Int64"].start, self.t_i64)
        self.assertEqual(t["Bool"].count, 46)

    def test_values_by_hash(self):
        t = self.sweep()
        g = lp.read_gamedata(self.m, t, self.keys)
        self.assertEqual(g["PlayerStatus.CurrentRupee [0xA77921D7 Int]"], 250)
        self.assertEqual(g["PlayerStatus.Life [0x31AB5580 Int]"], 12)
        self.assertEqual(g["CurrentStage [0x1D6189DA String64]"], "LostWood_Child")
        self.assertEqual(g["Monster's Bane [0xF7CB0EE2 Int64]"], 1234)
        self.assertEqual(g["GUESS Hero of Historic Battles [0x9004BD5A Int64]"], 3)
        self.assertEqual(g["GUESS Explorer [0x15EA6AA2 Int64]"], 17)
        self.assertEqual(g["Step_Meet_GreatFairy [0x682D1169 Enum]"], lp.COMPLETE)
        self.assertEqual(g["IsVisitLocation.BottomOfTheWell [0xA8E8F6F0 Bool]".replace("0xA8E8F6F0", "0x%08X" % lp.H("IsVisitLocation.BottomOfTheWell"))], True)
        self.assertEqual(g["IsVisitLocation.DeathMountainCrater [0x%08X Bool]" % lp.H("IsVisitLocation.DeathMountainCrater")], False)

    def test_live_change_is_seen_and_copy_split_reported(self):
        t = self.sweep()
        rec = t["Int"].record(self.m, 0xA77921D7)
        put_u32(self.m, rec + 0x1C, 300)       # first copy changes, second trails
        g = lp.read_gamedata(self.m, t, self.keys)
        self.assertEqual(g["PlayerStatus.CurrentRupee [0xA77921D7 Int]"], {"value": 300, "copy": 250})

    def test_vtable_change_hides_value(self):
        t = self.sweep()
        rec = t["Int"].record(self.m, 0xA77921D7)
        put_u64(self.m, rec, 0xDEAD)
        self.assertNotIn("PlayerStatus.CurrentRupee [0xA77921D7 Int]", lp.read_gamedata(self.m, t, self.keys))

    def test_cache_roundtrip(self):
        t = self.sweep()
        t2 = {k: lp.Table.from_json(v.to_json()) for k, v in t.items()}
        self.assertEqual(lp.read_gamedata(self.m, t, self.keys), lp.read_gamedata(self.m, t2, self.keys))

    def test_manager_fast_path_for_int64(self):
        mgr = HEAP + 0x700000
        put_u64(self.m, MAIN + lp.OFF_GAMEDATA_MGR, mgr - G)
        size, mapb = 16, HEAP + 0x710000
        put_u32(self.m, mgr + 0x850, 7); put_u64(self.m, mgr + 0x858, self.t_i64 - G)
        put_u64(self.m, mgr + 0x860, mapb - G); put_u32(self.m, mgr + 0x86C, size)
        self.m.write(mapb, bytes(size * 8))
        for i, h in enumerate([0xF7CB0EE2, 0x9004BD5A, 0x15EA6AA2]):   # linear-probe slots
            slot = h % size
            while self.m.read(mapb + slot * 8, 8) != b"\0" * 8:
                slot = (slot + 1) % size
            self.m.write(mapb + slot * 8, struct.pack("<II", h, i))
        tb = lp.int64_via_manager(self.m, self.p, MAIN, {0xF7CB0EE2, 0x9004BD5A, 0x15EA6AA2, 0x1})
        self.assertIsNotNone(tb)
        self.assertEqual(tb.read(self.m, 0x9004BD5A)[0], 3)
        self.assertIsNone(tb.read(self.m, 0x1))

    def test_manager_fast_path_rejects_garbage(self):
        self.assertIsNone(lp.int64_via_manager(self.m, self.p, MAIN, {1}))

    def test_snapshot_and_diff(self):
        t = self.sweep()
        s1 = lp.snapshot(self.m, self.p, MAIN, t, self.keys, label="before", raw=True)
        self.assertIn("raw", s1); self.assertEqual(s1["label"], "before")
        put_u32(self.m, self.a["em"] + 0x3C, 99)
        put_u32(self.m, self.a["em"] + 0xB8, 0)
        s2 = lp.snapshot(self.m, self.p, MAIN, t, self.keys, label="after")
        d = lp.diff_flat(s1, s2)
        self.assertEqual(d["event.index@+0x3C"], (12, 99))
        self.assertEqual(d["event.flags@+0xB8"], ("0x00004005", "0x00000000"))
        self.assertNotIn("wall", d); self.assertNotIn("label", d)


class TestExtras(TestTables):
    def test_derived_counts(self):
        t = self.sweep()
        s = lp.snapshot(self.m, self.p, MAIN, t, self.keys)
        d = s["derived"]
        self.assertEqual(d["Traveler(IsVisitLocation true of 36 read)"], 18)       # every other bool set in the fixture
        self.assertEqual(d["QuestChallenger(Step_ Complete of 2 read)"], 1)

    def test_dump_table_by_index(self):
        t = self.sweep()
        s = lp.snapshot(self.m, self.p, MAIN, t, self.keys, dump_types=["Int64"])
        d = s["dump"]["Int64"]
        self.assertEqual(d["#0[0xF7CB0EE2]"], 1234)
        self.assertEqual(len(d), 7)
        rec = t["Int64"].record(self.m, 0x9004BD5A)
        self.m.write(rec + 0x20, struct.pack("<qq", 4, 4))
        s2 = lp.snapshot(self.m, self.p, MAIN, t, self.keys, dump_types=["Int64"])
        ch = lp.diff_flat(s, s2)
        self.assertEqual(ch["dump.Int64.#1[0x9004BD5A]"], (3, 4))
        self.assertEqual(ch["gamedata.GUESS Hero of Historic Battles [0x9004BD5A Int64]"], (3, 4))

    def test_raw_diff_names_offsets(self):
        t = self.sweep()
        s1 = lp.snapshot(self.m, self.p, MAIN, t, [], raw=True)
        put_u32(self.m, self.a["scene"] + 0x60, 7)
        s2 = lp.snapshot(self.m, self.p, MAIN, t, [], raw=True)
        self.assertEqual(lp.diff_flat(s1, s2), {"raw.scene.+0x060": ("00000000", "00000007")})

    def test_engine_hearts_scan(self):
        base = HEAP + 0x900000
        put_u64(self.m, base, 0x84AAAAAA); put_u32(self.m, base + 8, 20); put_u32(self.m, base + 12, lp.LIFE_H)
        put_u64(self.m, base + 16, 0x84AAAAAA); put_u32(self.m, base + 24, 48); put_u32(self.m, base + 28, lp.MAXLIFE_H)
        # a decoy: Life hash without MaxLife behind it
        put_u64(self.m, base + 0x100, 0x84AAAAAA); put_u32(self.m, base + 0x108, 5); put_u32(self.m, base + 0x10C, lp.LIFE_H)
        pairs = lp.find_engine_hearts(self.m, self.p, windows=[(HEAP + 0x900000, HEAP + 0x901000)])
        self.assertEqual(pairs, [(base, base + 16)])
        self.assertEqual(lp.read_engine_hearts(self.m, pairs)[f"pair0@0x{base:X}"], {"Life(quarter hearts)": 20, "MaxLife": 48, "vtable": "0x84AAAAAA"})

    def test_diff_cli_skips_unchanged(self):
        import io, json, tempfile, contextlib
        t = self.sweep()
        a = lp.snapshot(self.m, self.p, MAIN, t, [], label="one")
        b = lp.snapshot(self.m, self.p, MAIN, t, [], label="two")
        put_u32(self.m, self.a["em"] + 0x3C, 3)
        c = lp.snapshot(self.m, self.p, MAIN, t, [], label="three")
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "x.jsonl")
            with open(f, "w", encoding="utf-8") as fh:
                for r in (a, b, c):
                    fh.write(json.dumps(r) + "\n")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                lp.main(["--diff", f])
        self.assertEqual(out.getvalue().count("--"), 1)
        self.assertIn("event.index@+0x3C: 12 -> 3", out.getvalue())


class TestMeasureClock(unittest.TestCase):
    def test_rate_and_wrap(self):
        m, a = build_world()
        p = lp.PROFILES["hookshot"]
        now = [0.0]
        clock_addr = a["helper"] + 0x08
        # game runs at 72 game seconds per real second (a 20-minute day); start near midnight to force a wrap
        state = {"v": DAY_START}

        def sleep(dt):
            now[0] += dt
            state["v"] = (state["v"] + int(72 * dt)) % lp.DAY
            put_u32(m, clock_addr, state["v"])
        put_u32(m, clock_addr, state["v"])
        res = lp.measure_clock(m, p, MAIN, 30, interval=1.0, sleep=sleep, clock=lambda: now[0])
        r = res["helper.u32@+0x08"]
        self.assertAlmostEqual(r["game_s_per_real_s"], 72.0, places=1)
        self.assertAlmostEqual(r["real_s_per_game_day"], 1200.0, places=0)
        self.assertTrue(r["monotonic"])
        self.assertEqual(res["helper.u32@+0x28"]["game_seconds_advanced"], 0)   # a constant is not a clock


DAY_START = lp.DAY - 500


if __name__ == "__main__":
    unittest.main(verbosity=1)
