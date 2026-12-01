#!/usr/bin/env python3
"""Check every data/*.json file against its schema in schemas/.

Stdlib only; supports the subset of JSON Schema the schemas use:
type, properties, required, items, additionalProperties, enum.
Usage: python3 tools/validate.py   (run from the repo root)
"""
import glob, json, os, sys

TYPES = {
    "string": str, "boolean": bool, "null": type(None),
    "array": list, "object": dict,
}

def type_ok(v, t):
    if t == "integer":
        return isinstance(v, int) and not isinstance(v, bool)
    if t == "number":
        return isinstance(v, (int, float)) and not isinstance(v, bool)
    return isinstance(v, TYPES[t])

def check(v, s, path, errs):
    t = s.get("type")
    if t is not None:
        ts = t if isinstance(t, list) else [t]
        if not any(type_ok(v, x) for x in ts):
            errs.append(f"{path}: expected {ts}, got {type(v).__name__}")
            return
    if "enum" in s and v not in s["enum"]:
        errs.append(f"{path}: {v!r} not in {s['enum']}")
    if isinstance(v, dict):
        for k in s.get("required", []):
            if k not in v:
                errs.append(f"{path}: missing '{k}'")
        props = s.get("properties", {})
        extra = s.get("additionalProperties")
        for k, x in v.items():
            if k in props:
                check(x, props[k], f"{path}.{k}", errs)
            elif isinstance(extra, dict):
                check(x, extra, f"{path}.{k}", errs)
    if isinstance(v, list) and "items" in s:
        for i, x in enumerate(v):
            check(x, s["items"], f"{path}[{i}]", errs)

def main():
    pairs = []
    for f in sorted(glob.glob("data/*.json")):
        pairs.append((f, f"schemas/{os.path.basename(f)[:-5]}.schema.json"))
    for f in sorted(glob.glob("data/keys/*.json")):
        name = "index" if f.endswith("index.json") else "key-category"
        pairs.append((f, f"schemas/keys/{name}.schema.json"))
    bad = 0
    for data_file, schema_file in pairs:
        with open(data_file, encoding="utf8") as a, open(schema_file, encoding="utf8") as b:
            data, schema = json.load(a), json.load(b)
        errs = []
        check(data, schema, "$", errs)
        print(("FAIL " if errs else "ok   ") + data_file)
        for e in errs[:5]:
            print("     " + e)
        bad += bool(errs)
    sys.exit(1 if bad else 0)

main()
