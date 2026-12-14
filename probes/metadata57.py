"""Compare only installation metadata types. Never request registry payloads."""
import argparse
import ctypes as ct
import json
from pathlib import Path
import winreg

FIELDS = ("installdir", "version")


def host_types():
    query = ct.WinDLL("advapi32").RegQueryValueExW
    query.argtypes = [ct.c_void_p, ct.c_wchar_p, ct.c_void_p, ct.POINTER(ct.c_uint32),
                      ct.c_void_p, ct.c_void_p]
    query.restype = ct.c_long
    types = {}
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\KONAMI\PES2013", 0,
                        winreg.KEY_WOW64_32KEY | winreg.KEY_QUERY_VALUE) as handle:
        for field in FIELDS:
            kind = ct.c_uint32()
            rc = query(int(handle), field, None, ct.byref(kind), None, None)
            if rc not in (0, 2):
                raise ct.WinError(rc)
            types[field] = None if rc == 2 else ("REG_SZ" if kind.value == winreg.REG_SZ else kind.value)
    return types


def summarize(path):
    raw = json.loads(path.read_text(encoding="utf8"))
    run = raw["runs"][0]
    events = run["events"]
    calls = run.get("details", [])
    opens = [x for x in calls if "guest57" in x and x["status"] == 0]
    if not opens:
        raise ValueError("Missing installation metadata trace")
    pairs = []
    for entry in opens:
        seq = entry["seq"]
        q = next((x for x in calls if x.get("seq") == seq + 1 and "category57" in x), None)
        pairs.append(dict(openSeq=seq, guest={k:entry["guest57"][k] for k in FIELDS},
                          category=q["category57"] if q else None, status=q["status"] if q else None))
    return dict(edge=raw["edge"], lookups=pairs,
                dialogMs=[e["ms"] for e in events if e["stage"] == "dialog"],
                present=any(e["stage"] == "first_present" for e in events))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records", nargs="+", type=Path)
    args = parser.parse_args()
    print(json.dumps(dict(host32=host_types(), runs=[summarize(p) for p in args.records]), indent=2))
